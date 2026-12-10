"""Scientific integrity and consistency checks.

Two layers are provided:

* :func:`check_change` compares an original and a proposed text and blocks any
  edit that alters numbers, units, statistics, or citations. It also flags
  likely meaning changes (negation, direction, modality, quantity, causality,
  significance).
* :func:`check_document` checks a manuscript for abbreviation conflicts,
  terminology variants, and missing/duplicate/unreferenced figure and table
  labels. These findings are advisory unless marked as errors.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from manumint.core.models import Block, BlockKind, Document, Suggestion
from manumint.integrity.models import IntegrityIssue, IntegrityReport, IssueCode, Severity
from manumint.utils.validate import (
    citation_tokens,
    citations_preserved,
    numbers_preserved,
    numeric_tokens,
    stats_preserved,
    stats_tokens,
    unit_tokens,
    units_preserved,
)


def _issue(
    code: IssueCode,
    message: str,
    severity: Severity,
    block_index: int | None = None,
    original: str = "",
    proposed: str = "",
) -> IntegrityIssue:
    return IntegrityIssue(
        code=code,
        message=message,
        severity=severity,
        block_index=block_index,
        original=original,
        proposed=proposed,
    )


def _format_tokens(tokens: tuple[str, ...]) -> str:
    if not tokens:
        return "(none)"
    return ", ".join(tokens)


def check_change(
    original: str,
    proposed: str,
    block_index: int | None = None,
) -> IntegrityReport:
    """Check a single proposed edit for preservation and meaning risks."""
    if original == proposed:
        return IntegrityReport()

    issues: list[IntegrityIssue] = []

    if not numbers_preserved(original, proposed):
        issues.append(
            _issue(
                IssueCode.NUMERIC_CHANGED,
                f"Numeric values changed: {_format_tokens(numeric_tokens(original))} "
                f"-> {_format_tokens(numeric_tokens(proposed))}",
                Severity.ERROR,
                block_index,
                original,
                proposed,
            )
        )

    if not units_preserved(original, proposed):
        issues.append(
            _issue(
                IssueCode.UNIT_CHANGED,
                f"Units changed: {_format_tokens(unit_tokens(original))} "
                f"-> {_format_tokens(unit_tokens(proposed))}",
                Severity.ERROR,
                block_index,
                original,
                proposed,
            )
        )

    if not stats_preserved(original, proposed):
        issues.append(
            _issue(
                IssueCode.STAT_CHANGED,
                f"Statistical expressions changed: {_format_tokens(stats_tokens(original))} "
                f"-> {_format_tokens(stats_tokens(proposed))}",
                Severity.ERROR,
                block_index,
                original,
                proposed,
            )
        )

    if not citations_preserved(original, proposed):
        issues.append(
            _issue(
                IssueCode.CITATION_CHANGED,
                f"Citations changed: {_format_tokens(citation_tokens(original))} "
                f"-> {_format_tokens(citation_tokens(proposed))}",
                Severity.ERROR,
                block_index,
                original,
                proposed,
            )
        )

    issues.extend(_meaning_issues(original, proposed, block_index))
    return IntegrityReport(tuple(issues))


_NEGATION_RE = re.compile(
    r"\b(?:not|no|never|none|neither|nor|without|cannot|can't|don't|doesn't|didn't|"
    r"isn't|aren't|wasn't|weren't|hasn't|haven't|hadn't|won't|wouldn't|shouldn't|"
    r"couldn't|mustn't)\b",
    re.IGNORECASE,
)

_DIRECTION_AXES: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    (
        ("increase", "increased", "increases", "increasing"),
        ("decrease", "decreased", "decreases", "decreasing"),
    ),
    (
        ("higher", "high", "greater", "more", "above", "up"),
        ("lower", "low", "smaller", "less", "below", "down"),
    ),
    (("positive",), ("negative",)),
    (
        ("before", "prior", "earlier", "preceding"),
        ("after", "subsequent", "later", "following"),
    ),
    (("gain", "profit"), ("loss", "deficit")),
    (("accept", "accepted"), ("reject", "rejected")),
)

_DIRECTION_MAP: dict[str, tuple[int, int]] = {}
for _axis, (_positive, _negative) in enumerate(_DIRECTION_AXES):
    for _side, _terms in enumerate((_positive, _negative)):
        for _term in _terms:
            _DIRECTION_MAP[_term] = (_axis, _side)

_MODALITY_MAP = {
    "may": "possibility",
    "might": "possibility",
    "could": "possibility",
    "can": "ability",
    "will": "future",
    "would": "conditional",
    "should": "obligation",
    "must": "obligation",
}

_QUANTIFIER_REWRITES = (
    (re.compile(r"\bthe vast majority of\b", re.IGNORECASE), "most"),
    (re.compile(r"\bthe majority of\b", re.IGNORECASE), "most"),
    (re.compile(r"\ba large number of\b", re.IGNORECASE), "many"),
    (re.compile(r"\ba number of\b", re.IGNORECASE), "several"),
)
_QUANTIFIER_MAP = {
    "all": "all",
    "every": "all",
    "each": "all",
    "both": "all",
    "most": "most",
    "many": "many",
    "numerous": "many",
    "several": "some",
    "some": "some",
    "few": "few",
    "none": "none",
    "no": "none",
}

_CAUSAL_STRONG_RE = re.compile(
    r"\b(?:cause[sd]?|causing|because(?:\s+of)?|due\s+to|leads?\s+to|led\s+to|"
    r"results?\s+in|resulted\s+in|resulting\s+in|as\s+a\s+result\s+of)\b",
    re.IGNORECASE,
)
_CAUSAL_WEAK_RE = re.compile(
    r"\b(?:associated|association|correlated|correlation|linked|link|relationship)\b",
    re.IGNORECASE,
)
_SIGNIFICANCE = {
    "significant",
    "significantly",
    "nonsignificant",
    "non-significant",
    "insignificant",
}

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’-]*")


def _normalized(text: str) -> str:
    return " ".join(text.replace("’", "'").lower().split())


def _negation_count(text: str) -> int:
    return len(_NEGATION_RE.findall(text))


def _direction_signature(text: str) -> tuple[tuple[int, int], ...]:
    words = _WORD_RE.findall(text.lower())
    return tuple(_DIRECTION_MAP[word] for word in words if word in _DIRECTION_MAP)


def _modalities(text: str) -> tuple[str, ...]:
    words = _WORD_RE.findall(text.lower())
    return tuple(_MODALITY_MAP[word] for word in words if word in _MODALITY_MAP)


def _quantifiers(text: str) -> tuple[str, ...]:
    lowered = text
    for pattern, replacement in _QUANTIFIER_REWRITES:
        lowered = pattern.sub(replacement, lowered)
    words = _WORD_RE.findall(lowered.lower())
    return tuple(_QUANTIFIER_MAP[word] for word in words if word in _QUANTIFIER_MAP)


def _causal_class(text: str) -> str | None:
    if _CAUSAL_STRONG_RE.search(text):
        return "strong"
    if _CAUSAL_WEAK_RE.search(text):
        return "weak"
    return None


def _significance_terms(text: str) -> tuple[str, ...]:
    words = _WORD_RE.findall(text.lower())
    return tuple(word for word in words if word in _SIGNIFICANCE)


def _meaning_issues(
    original: str,
    proposed: str,
    block_index: int | None,
) -> list[IntegrityIssue]:
    issues: list[IntegrityIssue] = []

    old_negations = _negation_count(original)
    new_negations = _negation_count(proposed)
    if old_negations != new_negations:
        issues.append(
            _issue(
                IssueCode.NEGATION_CHANGED,
                f"Negation count changed ({old_negations} -> {new_negations}); "
                "verify the claim is unchanged.",
                Severity.WARNING,
                block_index,
                original,
                proposed,
            )
        )

    old_direction = _direction_signature(original)
    new_direction = _direction_signature(proposed)
    if old_direction != new_direction:
        issues.append(
            _issue(
                IssueCode.DIRECTION_CHANGED,
                "Direction/comparison terms changed; verify the scientific claim.",
                Severity.WARNING,
                block_index,
                original,
                proposed,
            )
        )

    old_modalities = _modalities(original)
    new_modalities = _modalities(proposed)
    if old_modalities and new_modalities and old_modalities != new_modalities:
        issues.append(
            _issue(
                IssueCode.MODALITY_CHANGED,
                f"Modality changed ({', '.join(old_modalities)} -> "
                f"{', '.join(new_modalities)}); verify certainty.",
                Severity.WARNING,
                block_index,
                original,
                proposed,
            )
        )

    old_quantifiers = _quantifiers(original)
    new_quantifiers = _quantifiers(proposed)
    if old_quantifiers and new_quantifiers and old_quantifiers != new_quantifiers:
        issues.append(
            _issue(
                IssueCode.QUANTITY_CHANGED,
                f"Quantity language changed ({', '.join(old_quantifiers)} -> "
                f"{', '.join(new_quantifiers)}).",
                Severity.WARNING,
                block_index,
                original,
                proposed,
            )
        )

    old_causal = _causal_class(original)
    new_causal = _causal_class(proposed)
    if old_causal != new_causal:
        issues.append(
            _issue(
                IssueCode.CAUSAL_CHANGED,
                "Causal/associative language changed; verify no claim was added or removed.",
                Severity.WARNING,
                block_index,
                original,
                proposed,
            )
        )

    old_significance = _significance_terms(original)
    new_significance = _significance_terms(proposed)
    if old_significance != new_significance:
        issues.append(
            _issue(
                IssueCode.SIGNIFICANCE_CHANGED,
                "Statistical significance language changed; verify the reported result.",
                Severity.WARNING,
                block_index,
                original,
                proposed,
            )
        )

    return issues


_TERM_VARIANT_PAIRS: tuple[tuple[str, str], ...] = (
    ("data set", "dataset"),
    ("data sets", "datasets"),
    ("e-mail", "email"),
    ("micro-organism", "microorganism"),
    ("micro-organisms", "microorganisms"),
    ("well-being", "wellbeing"),
    ("non-significant", "nonsignificant"),
    ("per cent", "percent"),
    ("sub-sample", "subsample"),
    ("sub-samples", "subsamples"),
    ("time point", "timepoint"),
    ("time points", "timepoints"),
    ("co-variate", "covariate"),
    ("co-variates", "covariates"),
    ("pre-treatment", "pretreatment"),
    ("post-treatment", "posttreatment"),
    ("follow-up", "followup"),
    ("follow-ups", "followups"),
)

_ABBREVIATION_DEF_RE = re.compile(
    r"([A-Za-z][A-Za-z0-9-]*(?:\s+[A-Za-z0-9-]+){0,5})\s*\(([A-Z][A-Z0-9-]{2,9})\)"
)
_LEADING_WORDS = ("in this study ", "in the present study ", "the ", "a ", "an ")

_FIGURE_TABLE_LABEL_RE = re.compile(
    r"\b(fig(?:ure)?|table)\s*\.?\s*(\d+[a-z]?)\b",
    re.IGNORECASE,
)
_FIGURE_TABLE_CAPTION_RE = re.compile(
    r"^\s*(fig(?:ure)?|table)\s*\.?\s*(\d+[a-z]?)\b",
    re.IGNORECASE,
)


def _text_blocks(document: Document) -> list[Block]:
    return [
        block
        for block in document.blocks
        if block.kind in {BlockKind.HEADING, BlockKind.PARAGRAPH, BlockKind.CAPTION}
    ]


def _term_pattern(term: str) -> re.Pattern[str]:
    words = re.split(r"\s+", term)
    body = r"[\s-]+".join(re.escape(word) for word in words)
    return re.compile(rf"(?<!\w){body}(?!\w)", re.IGNORECASE)


def _normalize_expansion(text: str) -> str:
    normalized = " ".join(text.replace("’", "'").lower().split())
    changed = True
    while changed:
        changed = False
        for prefix in _LEADING_WORDS:
            if normalized.startswith(prefix):
                normalized = normalized[len(prefix) :].strip()
                changed = True
    return normalized


def _terminology_issues(document: Document) -> list[IntegrityIssue]:
    entries = [(block.index, block.text) for block in _text_blocks(document)]
    issues: list[IntegrityIssue] = []

    for left, right in _TERM_VARIANT_PAIRS:
        left_pattern = _term_pattern(left)
        right_pattern = _term_pattern(right)
        left_hits = [
            index
            for index, text in entries
            if left_pattern.search(text) and not right_pattern.search(text)
        ]
        right_hits = [
            index
            for index, text in entries
            if right_pattern.search(text) and not left_pattern.search(text)
        ]
        if left_hits and right_hits:
            issues.append(
                _issue(
                    IssueCode.TERM_VARIANT,
                    f"Inconsistent term variants in the manuscript: "
                    f"'{left}' (blocks {left_hits}) and '{right}' (blocks {right_hits}).",
                    Severity.WARNING,
                )
            )

    definitions: dict[
        str,
        list[tuple[str, tuple[int, int], tuple[tuple[int, int], tuple[int, int]]]],
    ] = {}
    for order, (_block_index, text) in enumerate(entries):
        for match in _ABBREVIATION_DEF_RE.finditer(text):
            abbreviation = match.group(2).upper()
            definitions.setdefault(abbreviation, []).append(
                (
                    _normalize_expansion(match.group(1)),
                    (order, match.start()),
                    ((order, match.start(2)), (order, match.end(2))),
                )
            )

    for abbreviation, found in sorted(definitions.items()):
        expansions = {expansion for expansion, _, _ in found if expansion}
        if len(expansions) > 1:
            issues.append(
                _issue(
                    IssueCode.ABBREVIATION_CONFLICT,
                    f"Abbreviation '{abbreviation}' is defined with conflicting expansions: "
                    f"{', '.join(sorted(expansions))}.",
                    Severity.ERROR,
                )
            )

        first_definition = min(position for _, position, _ in found)
        use_pattern = re.compile(rf"\b{re.escape(abbreviation)}\b")
        definition_spans = [span for _, _, span in found]
        use_before = False
        used_after = False
        for order, (_block_index, text) in enumerate(entries):
            for match in use_pattern.finditer(text):
                position = (order, match.start())
                if any(start <= position < end for start, end in definition_spans):
                    continue
                if position < first_definition:
                    use_before = True
                else:
                    used_after = True
                if use_before and used_after:
                    break
            if use_before and used_after:
                break

        if use_before:
            issues.append(
                _issue(
                    IssueCode.ABBREVIATION_BEFORE_DEFINITION,
                    f"Abbreviation '{abbreviation}' is used before it is defined.",
                    Severity.WARNING,
                )
            )
        if not used_after and not use_before:
            issues.append(
                _issue(
                    IssueCode.ABBREVIATION_UNUSED,
                    f"Abbreviation '{abbreviation}' is defined but not used elsewhere.",
                    Severity.INFO,
                )
            )

    return issues


def _normalize_label(kind: str, number: str) -> tuple[str, str]:
    normalized_kind = "figure" if kind.lower().startswith("fig") else "table"
    return normalized_kind, number.lower()


def _figure_table_issues(document: Document) -> list[IntegrityIssue]:
    defined: dict[tuple[str, str], list[int]] = {}
    for block in document.blocks:
        if block.kind is not BlockKind.CAPTION:
            continue
        match = _FIGURE_TABLE_CAPTION_RE.match(block.text)
        if match:
            label = _normalize_label(match.group(1), match.group(2))
            defined.setdefault(label, []).append(block.index)

    issues: list[IntegrityIssue] = []
    referenced: set[tuple[str, str]] = set()

    for block in document.blocks:
        if block.kind in {BlockKind.REFERENCE, BlockKind.TABLE}:
            continue
        text = block.text
        if block.kind is BlockKind.CAPTION:
            first = _FIGURE_TABLE_CAPTION_RE.match(text)
            if first:
                text = text[: first.start()] + text[first.end() :]
        for match in _FIGURE_TABLE_LABEL_RE.finditer(text):
            label = _normalize_label(match.group(1), match.group(2))
            referenced.add(label)
            if label not in defined:
                kind, number = label
                issues.append(
                    _issue(
                        IssueCode.MISSING_FIGURE_OR_TABLE,
                        f"{kind.capitalize()} {number} is referenced but no matching caption "
                        "was found.",
                        Severity.ERROR,
                        block.index,
                    )
                )

    for label, blocks in defined.items():
        kind, number = label
        if len(blocks) > 1:
            issues.append(
                _issue(
                    IssueCode.DUPLICATE_FIGURE_OR_TABLE,
                    f"{kind.capitalize()} {number} has multiple captions (blocks {blocks}).",
                    Severity.ERROR,
                )
            )
        if label not in referenced:
            issues.append(
                _issue(
                    IssueCode.UNREFERENCED_FIGURE_OR_TABLE,
                    f"{kind.capitalize()} {number} has a caption but is not referenced "
                    "in the text.",
                    Severity.WARNING,
                    blocks[0],
                )
            )

    return issues


def check_document(document: Document) -> IntegrityReport:
    """Check manuscript-level terminology, abbreviation, and label consistency."""
    issues = [
        *_terminology_issues(document),
        *_figure_table_issues(document),
    ]
    return IntegrityReport(tuple(dict.fromkeys(issues)))


@dataclass(frozen=True)
class IntegrityChecker:
    """Convenience facade combining edit-level and document-level checks."""

    def check_change(
        self, original: str, proposed: str, block_index: int | None = None
    ) -> IntegrityReport:
        return check_change(original, proposed, block_index)

    def check_document(self, document: Document) -> IntegrityReport:
        return check_document(document)

    def check_document_and_suggestions(
        self, document: Document, suggestions: Sequence[Suggestion] = ()
    ) -> IntegrityReport:
        report = self.check_document(document)
        for suggestion in suggestions:
            report = report.merge(
                self.check_change(
                    suggestion.original,
                    suggestion.proposed,
                    suggestion.block_index,
                )
            )
        return report.deduplicated()

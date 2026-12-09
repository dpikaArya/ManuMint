"""Evaluate guideline-derived requirements against a manuscript."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

from manumint.compliance.models import (
    ChecklistItem,
    CheckStatus,
    ComplianceReport,
    Requirement,
    RequirementCategory,
)
from manumint.core.models import Block, BlockKind, Document

_WORD_RE = re.compile(r"\b[\w'-]+\b")
_STRUCTURED_LABELS = ("background", "objective", "methods", "results", "conclusion")
_NUMBERED_REFERENCE_RE = re.compile(r"^\s*(?:\[\d+\]|\d+[.)])\s*\S")
_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}[a-z]?\b", re.IGNORECASE)
_SPELLING_PAIRS = (
    ("analyze", "analyse"),
    ("analyzed", "analysed"),
    ("analyzes", "analyses"),
    ("analyzing", "analysing"),
    ("behavior", "behaviour"),
    ("behaviors", "behaviours"),
    ("color", "colour"),
    ("colors", "colours"),
    ("center", "centre"),
    ("centers", "centres"),
    ("fiber", "fibre"),
    ("fibers", "fibres"),
    ("labeled", "labelled"),
    ("labeling", "labelling"),
    ("liter", "litre"),
    ("liters", "litres"),
    ("meter", "metre"),
    ("meters", "metres"),
    ("modeled", "modelled"),
    ("modeling", "modelling"),
    ("organization", "organisation"),
    ("organize", "organise"),
    ("organized", "organised"),
)
_US_TERMS = {us for us, _ in _SPELLING_PAIRS}
_UK_TERMS = {uk for _, uk in _SPELLING_PAIRS}


class ComplianceError(ValueError):
    """Raised when checklist evaluation cannot proceed."""


def _normalized(text: str) -> str:
    return " ".join(text.casefold().split())


def _header_matches(actual: str, expected: str) -> bool:
    return bool(re.search(rf"\b{re.escape(_normalized(expected))}\b", _normalized(actual)))


def _headings(document: Document) -> list[Block]:
    return [block for block in document.blocks if block.kind is BlockKind.HEADING]


def _section_body(document: Document, names: Iterable[str]) -> tuple[str, int] | None:
    wanted = tuple(_normalized(name) for name in names)
    blocks = document.blocks
    for position, block in enumerate(blocks):
        if block.kind is not BlockKind.HEADING:
            continue
        actual = _normalized(block.text)
        if not any(re.search(rf"\b{re.escape(name)}\b", actual) for name in wanted):
            continue
        body: list[str] = []
        for following in blocks[position + 1 :]:
            if following.kind is BlockKind.HEADING:
                break
            if re.match(r"^\s*keywords?\s*[:\-\u2013]", following.text, re.IGNORECASE):
                break
            if following.kind in {BlockKind.PARAGRAPH, BlockKind.CAPTION}:
                body.append(following.text)
        return "\n".join(body), block.index
    return None


def _keywords_entry(document: Document) -> tuple[str, int] | None:
    blocks = document.blocks
    for position, block in enumerate(blocks):
        text = block.text.strip()
        if block.kind is BlockKind.HEADING and _header_matches(text, "keywords"):
            for following in blocks[position + 1 :]:
                if following.kind is BlockKind.HEADING:
                    break
                if following.kind is BlockKind.PARAGRAPH and following.text.strip():
                    return following.text, following.index
            return "", block.index
        match = re.match(r"^\s*keywords?\s*[:\-\u2013]\s*(.*)$", text, re.IGNORECASE)
        if block.kind is BlockKind.PARAGRAPH and match:
            return match.group(1), block.index
    return None


def _keyword_terms(raw: str) -> list[str]:
    cleaned = re.sub(r"^\s*keywords?\s*[:\-\u2013]\s*", "", raw, flags=re.IGNORECASE)
    return [term.strip(" .") for term in re.split(r"[,;]", cleaned) if term.strip(" .")]


def _word_count(text: str) -> int:
    return len(_WORD_RE.findall(text))


def _check_abstract(document: Document, requirement: Requirement) -> ChecklistItem:
    required = bool(requirement.get("required", True))
    found = _section_body(document, ("abstract",))
    if found is None:
        status = CheckStatus.FAIL if required else CheckStatus.PASS
        detail = "Abstract required but no Abstract heading was found."
        if not required:
            detail = "Abstract is not required by this guideline."
        return ChecklistItem(requirement, status, detail)
    body, block_index = found
    words = _word_count(body)
    max_words = requirement.get("max_words")
    if isinstance(max_words, int) and words > max_words:
        return ChecklistItem(
            requirement,
            CheckStatus.FAIL,
            f"Abstract has {words} words; guideline maximum is {max_words}.",
            block_index,
        )
    if requirement.get("structured"):
        labels = sum(label in body.casefold() for label in _STRUCTURED_LABELS)
        if labels < 2:
            return ChecklistItem(
                requirement,
                CheckStatus.FAIL,
                "Guideline requires a structured abstract, but structured labels were not found.",
                block_index,
            )
    detail = f"Abstract present ({words} words)."
    if isinstance(max_words, int):
        detail += f" Limit: {max_words}."
    return ChecklistItem(requirement, CheckStatus.PASS, detail, block_index)


def _check_keywords(document: Document, requirement: Requirement) -> ChecklistItem:
    required = bool(requirement.get("required", True))
    found = _keywords_entry(document)
    if found is None:
        status = CheckStatus.FAIL if required else CheckStatus.PASS
        detail = "Keywords required but no Keywords heading or line was found."
        if not required:
            detail = "Keywords are not required by this guideline."
        return ChecklistItem(requirement, status, detail)
    raw, block_index = found
    terms = _keyword_terms(raw)
    count = len(terms)
    minimum = requirement.get("min_keywords")
    maximum = requirement.get("max_keywords")
    if isinstance(minimum, int) and count < minimum:
        return ChecklistItem(
            requirement,
            CheckStatus.FAIL,
            f"Found {count} keywords; guideline minimum is {minimum}.",
            block_index,
        )
    if isinstance(maximum, int) and count > maximum:
        return ChecklistItem(
            requirement,
            CheckStatus.FAIL,
            f"Found {count} keywords; guideline maximum is {maximum}.",
            block_index,
        )
    return ChecklistItem(
        requirement,
        CheckStatus.PASS,
        f"Keywords present ({count}).",
        block_index,
    )


def _check_headings(document: Document, requirement: Requirement) -> ChecklistItem:
    required = requirement.get("headings", ())
    if not isinstance(required, tuple) or not required:
        return ChecklistItem(
            requirement,
            CheckStatus.UNVERIFIABLE,
            "Guideline requests headings but does not name the required sections.",
        )
    actual = _headings(document)
    missing = [
        name
        for name in required
        if not any(_header_matches(block.text, name) for block in actual)
    ]
    if missing:
        return ChecklistItem(
            requirement,
            CheckStatus.FAIL,
            "Missing required heading(s): " + ", ".join(missing) + ".",
        )
    return ChecklistItem(
        requirement,
        CheckStatus.PASS,
        "Required heading(s) present: " + ", ".join(required) + ".",
    )


def _spelling_hits(document: Document, terms: set[str]) -> list[str]:
    hits: list[str] = []
    for block in document.blocks:
        if block.kind in {BlockKind.REFERENCE, BlockKind.TABLE}:
            continue
        for term in terms:
            if re.search(rf"\b{re.escape(term)}\b", block.text, re.IGNORECASE):
                hits.append(term)
    return sorted(set(hits))


def _check_spelling(document: Document, requirement: Requirement) -> ChecklistItem:
    style = requirement.get("style")
    us_hits = _spelling_hits(document, _US_TERMS)
    uk_hits = _spelling_hits(document, _UK_TERMS)
    if style == "american":
        if uk_hits:
            return ChecklistItem(
                requirement,
                CheckStatus.FAIL,
                "American English requested, but British variants were found: "
                + ", ".join(uk_hits[:5])
                + ".",
            )
        return ChecklistItem(requirement, CheckStatus.PASS, "No British spelling variants found.")
    if style == "british":
        if us_hits:
            return ChecklistItem(
                requirement,
                CheckStatus.FAIL,
                "British English requested, but American variants were found: "
                + ", ".join(us_hits[:5])
                + ".",
            )
        return ChecklistItem(requirement, CheckStatus.PASS, "No American spelling variants found.")
    if style in {"australian", "canadian"}:
        return ChecklistItem(
            requirement,
            CheckStatus.UNVERIFIABLE,
            f"No local spelling table is configured for {style} English.",
        )
    if us_hits and uk_hits:
        return ChecklistItem(
            requirement,
            CheckStatus.FAIL,
            "Mixed American/British spelling variants found: "
            + ", ".join(sorted(set(us_hits + uk_hits))[:8])
            + ".",
        )
    return ChecklistItem(
        requirement,
        CheckStatus.PASS,
        "No mixed American/British spelling variants found.",
    )


def _check_references(document: Document, requirement: Requirement) -> ChecklistItem:
    references = [
        block.text.strip()
        for block in document.blocks
        if block.kind is BlockKind.REFERENCE and block.text.strip()
    ]
    if not references:
        return ChecklistItem(
            requirement,
            CheckStatus.FAIL,
            "No reference entries were found.",
        )
    style = requirement.get("style")
    if style is None:
        return ChecklistItem(
            requirement,
            CheckStatus.PASS,
            f"Reference entries present ({len(references)}); no style was specified.",
        )
    if style in {"numbered", "vancouver"}:
        bad = [entry for entry in references if not _NUMBERED_REFERENCE_RE.match(entry)]
        if bad:
            return ChecklistItem(
                requirement,
                CheckStatus.FAIL,
                "Numbered references requested, but an entry is not numbered: "
                + bad[0][:80],
            )
        return ChecklistItem(
            requirement,
            CheckStatus.PASS,
            f"Numbered references detected ({len(references)}).",
        )
    if style in {"apa", "harvard", "chicago", "mla", "author-date", "author-year"}:
        bad = [entry for entry in references if not _YEAR_RE.search(entry)]
        if bad:
            return ChecklistItem(
                requirement,
                CheckStatus.FAIL,
                f"{style.upper()} references requested, but an entry has no year: "
                + bad[0][:80],
            )
        return ChecklistItem(
            requirement,
            CheckStatus.PASS,
            f"Author-year references detected ({len(references)}).",
        )
    return ChecklistItem(
        requirement,
        CheckStatus.UNVERIFIABLE,
        f"No local checker is configured for reference style '{style}'.",
    )


def _check_word_limit(document: Document, requirement: Requirement) -> ChecklistItem:
    text = "\n".join(
        block.text
        for block in document.blocks
        if block.kind not in {BlockKind.REFERENCE, BlockKind.TABLE}
    )
    words = _word_count(text)
    minimum = requirement.get("min_words")
    maximum = requirement.get("max_words")
    if not isinstance(minimum, int) and not isinstance(maximum, int):
        return ChecklistItem(
            requirement,
            CheckStatus.UNVERIFIABLE,
            "Guideline mentions a word limit but no numeric limit was extracted.",
        )
    if isinstance(minimum, int) and words < minimum:
        return ChecklistItem(
            requirement,
            CheckStatus.FAIL,
            f"Manuscript has {words} words; guideline minimum is {minimum}.",
        )
    if isinstance(maximum, int) and words > maximum:
        return ChecklistItem(
            requirement,
            CheckStatus.FAIL,
            f"Manuscript has {words} words; guideline maximum is {maximum}.",
        )
    return ChecklistItem(
        requirement,
        CheckStatus.PASS,
        f"Manuscript word count ({words}) satisfies the extracted limit.",
    )


def _evaluate(document: Document, requirement: Requirement) -> ChecklistItem:
    if requirement.category is RequirementCategory.ABSTRACT:
        return _check_abstract(document, requirement)
    if requirement.category is RequirementCategory.KEYWORDS:
        return _check_keywords(document, requirement)
    if requirement.category is RequirementCategory.HEADINGS:
        return _check_headings(document, requirement)
    if requirement.category is RequirementCategory.SPELLING:
        return _check_spelling(document, requirement)
    if requirement.category is RequirementCategory.REFERENCES:
        return _check_references(document, requirement)
    if requirement.category is RequirementCategory.WORD_LIMIT:
        return _check_word_limit(document, requirement)
    return ChecklistItem(
        requirement,
        CheckStatus.UNVERIFIABLE,
        "Requirement is not one of the locally checkable categories; review manually.",
    )


def build_checklist(
    document: Document,
    requirements: Sequence[Requirement],
    source: str | None = None,
) -> ComplianceReport:
    """Evaluate every extracted requirement against the manuscript."""
    return ComplianceReport(
        items=tuple(_evaluate(document, requirement) for requirement in requirements),
        source=source,
    )


def format_report(report: ComplianceReport) -> str:
    """Render a compact human-readable checklist."""
    if not report.items:
        return "No requirements were recognized in the supplied guidelines."
    lines = []
    if report.source:
        lines.append(f"Guidelines: {report.source}")
    for item in report.items:
        lines.append(
            f"[{item.status.value.upper()}] {item.requirement.category.value.upper()}: "
            f"{item.requirement.text}"
        )
        if item.detail:
            lines.append(f"  {item.detail}")
        if item.requirement.source:
            lines.append(f"  Source: {item.requirement.source}")
    return "\n".join(lines)

"""Conservative academic language polishing agent.

Suggestion-based only: it replaces a small set of high-confidence wordy
phrases and nominalizations with concise equivalents, preserving the author's
voice and scientific meaning. It never edits tables or reference lists.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from manumint.agents.base import BaseTextAgent, ReviewResult, match_case
from manumint.core.models import Block, BlockKind, SuggestionKind

_PHRASE_RULES: tuple[tuple[re.Pattern[str], str, str], ...] = (
    (re.compile(r"\bin order to\b", re.IGNORECASE), "to", "Concision"),
    (re.compile(r"\bdue to the fact that\b", re.IGNORECASE), "because", "Concision"),
    (re.compile(r"\bbased on the fact that\b", re.IGNORECASE), "because", "Concision"),
    (re.compile(r"\bin spite of the fact that\b", re.IGNORECASE), "although", "Concision"),
    (re.compile(r"\bin the event that\b", re.IGNORECASE), "if", "Concision"),
    (re.compile(r"\bat this point in time\b", re.IGNORECASE), "now", "Concision"),
    (re.compile(r"\bat the present time\b", re.IGNORECASE), "currently", "Concision"),
    (re.compile(r"\bprior to\b", re.IGNORECASE), "before", "Concision"),
    (re.compile(r"\bsubsequent to\b", re.IGNORECASE), "after", "Concision"),
    (re.compile(r"\bin close proximity to\b", re.IGNORECASE), "near", "Concision"),
    (re.compile(r"\bon a daily basis\b", re.IGNORECASE), "daily", "Concision"),
    (re.compile(r"\bfor the purpose of\b", re.IGNORECASE), "to", "Concision"),
    (re.compile(r"\bthe majority of\b", re.IGNORECASE), "most", "Concision"),
    (re.compile(r"\bthe vast majority of\b", re.IGNORECASE), "most", "Concision"),
    (re.compile(r"\ba large number of\b", re.IGNORECASE), "many", "Concision"),
    (re.compile(r"\ba number of\b", re.IGNORECASE), "several", "Concision"),
    (re.compile(r"\bhas the ability to\b", re.IGNORECASE), "can", "Concision"),
    (re.compile(r"\bhave the ability to\b", re.IGNORECASE), "can", "Concision"),
    (re.compile(r"\bhad the ability to\b", re.IGNORECASE), "could", "Concision"),
    (re.compile(r"\bwhether or not\b", re.IGNORECASE), "whether", "Concision"),
    (re.compile(r"\bfirst of all\b", re.IGNORECASE), "first", "Concision"),
    (re.compile(r"\bwith regard to\b", re.IGNORECASE), "regarding", "Concision"),
    (re.compile(r"\bin the near future\b", re.IGNORECASE), "soon", "Concision"),
    (re.compile(r"\bin the present study\b", re.IGNORECASE), "in this study", "Word choice"),
    (re.compile(r"\bas a result of\b", re.IGNORECASE), "because of", "Concision"),
    (re.compile(r"\bthe reason is because\b", re.IGNORECASE), "because", "Grammar"),
    (re.compile(r"\bit should be noted that\b", re.IGNORECASE), "note that", "Concision"),
)

_NOMINALIZATION_RULES: tuple[tuple[re.Pattern[str], str, str], ...] = (
    (
        re.compile(r"\bconducted an analysis of\b", re.IGNORECASE),
        "analyzed",
        "Clarity",
    ),
    (re.compile(r"\bconduct an analysis of\b", re.IGNORECASE), "analyze", "Clarity"),
    (re.compile(r"\bconducting an analysis of\b", re.IGNORECASE), "analyzing", "Clarity"),
    (re.compile(r"\bmade a comparison of\b", re.IGNORECASE), "compared", "Clarity"),
    (re.compile(r"\bmake a comparison of\b", re.IGNORECASE), "compare", "Clarity"),
    (re.compile(r"\bmaking a comparison of\b", re.IGNORECASE), "comparing", "Clarity"),
)

_UTILIZE_RE = re.compile(r"\butiliz(e|es|ed|ing)\b", re.IGNORECASE)
_UTILIZE_FORMS = {"e": "use", "es": "uses", "ed": "used", "ing": "using"}


def _apply_phrase_rules(
    text: str, rules: Iterable[tuple[re.Pattern[str], str, str]]
) -> tuple[str, list[str]]:
    reasons: list[str] = []

    for pattern, replacement, label in rules:

        def replace(
            match: re.Match[str],
            replacement: str = replacement,
            label: str = label,
        ) -> str:
            original = match.group(0)
            updated = match_case(original, replacement)
            reasons.append(f"{label}: '{original}' -> '{updated}'")
            return updated

        text = pattern.sub(replace, text)

    return text, reasons


def _fix_utilize(text: str) -> tuple[str, list[str]]:
    reasons: list[str] = []

    def replace(match: re.Match[str]) -> str:
        original = match.group(0)
        replacement = match_case(original, _UTILIZE_FORMS[match.group(1).lower()])
        reasons.append(f"Word choice: '{original}' -> '{replacement}'")
        return replacement

    return _UTILIZE_RE.sub(replace, text), reasons


class PolishingAgent(BaseTextAgent):
    """Clarity and concision suggestions using conservative, local rules."""

    name = "polishing"
    block_kinds = frozenset({BlockKind.PARAGRAPH, BlockKind.CAPTION})

    def review(self, text: str, block: Block) -> ReviewResult:
        reasons: list[str] = []

        updated, found = _apply_phrase_rules(text, _PHRASE_RULES)
        text = updated
        reasons.extend(found)

        updated, found = _apply_phrase_rules(text, _NOMINALIZATION_RULES)
        text = updated
        reasons.extend(found)

        updated, found = _fix_utilize(text)
        text = updated
        reasons.extend(found)

        return ReviewResult(
            text=text,
            reasons=tuple(dict.fromkeys(reasons)),
            kind=SuggestionKind.CLARITY,
        )

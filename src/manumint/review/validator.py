"""Conservative minimal-intervention assessment for proposed edits."""

from __future__ import annotations

import difflib
import re

from manumint.core.models import Suggestion, SuggestionKind
from manumint.review.models import RewriteAssessment, RewriteFlag

_WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['\u2019-][A-Za-z0-9]+)*")
_SENTENCE_RE = re.compile(r"[.!?]+(?:\s+|$)")

_LARGE_REWRITE_THRESHOLDS = {
    SuggestionKind.GRAMMAR: 0.35,
    SuggestionKind.CLARITY: 0.55,
    SuggestionKind.CONCISION: 0.55,
    SuggestionKind.COMPLIANCE: 0.45,
    SuggestionKind.CONSISTENCY: 0.45,
}
_MIN_CHANGED_WORDS = 5


def _words(text: str) -> list[str]:
    return _WORD_RE.findall(text.casefold())


def _sentence_count(text: str) -> int:
    return max(1, len(_SENTENCE_RE.findall(text)))


def assess_suggestion(suggestion: Suggestion) -> RewriteAssessment:
    """Flag edits that look like broad rewrites rather than minimal corrections."""
    old = _words(suggestion.original)
    new = _words(suggestion.proposed)
    if not old and not new:
        return RewriteAssessment(0.0, 0, 0)

    matcher = difflib.SequenceMatcher(a=old, b=new, autojunk=False)
    added = 0
    removed = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag in {"replace", "delete"}:
            removed += i2 - i1
        if tag in {"replace", "insert"}:
            added += j2 - j1

    denominator = max(len(old), len(new), 1)
    change_ratio = max(added, removed) / denominator
    flags: list[RewriteFlag] = []

    threshold = _LARGE_REWRITE_THRESHOLDS.get(suggestion.kind, 0.5)
    if max(added, removed) >= _MIN_CHANGED_WORDS and change_ratio >= threshold:
        flags.append(
            RewriteFlag(
                "large_rewrite",
                f"{suggestion.kind.value} suggestion changes "
                f"{round(change_ratio * 100)}% of the block's words.",
            )
        )

    if added >= 8 and added / max(len(old), 1) >= 0.25:
        flags.append(
            RewriteFlag(
                "content_added",
                f"Suggestion adds {added} words; verify that no new claim was introduced.",
            )
        )
    if removed >= 8 and removed / max(len(old), 1) >= 0.25:
        flags.append(
            RewriteFlag(
                "content_removed",
                f"Suggestion removes {removed} words; verify that no content was lost.",
            )
        )

    sentence_delta = abs(
        _sentence_count(suggestion.proposed) - _sentence_count(suggestion.original)
    )
    if sentence_delta >= 2:
        flags.append(
            RewriteFlag(
                "sentence_structure_changed",
                f"Sentence count changes by {sentence_delta}; review structure and flow.",
            )
        )

    return RewriteAssessment(
        change_ratio=round(change_ratio, 3),
        added_words=added,
        removed_words=removed,
        flags=tuple(flags),
    )

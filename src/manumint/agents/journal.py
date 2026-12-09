"""Journal-specific language agent driven only by user-supplied preferences.

No journal requirements are inferred or invented. The profile is provided by
the author (or later from their journal guidelines), and the agent applies only
explicit preferred-term substitutions.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from manumint.agents.base import BaseTextAgent, ReviewResult, match_case
from manumint.core.models import Block, BlockKind, SuggestionKind


@dataclass(frozen=True)
class JournalProfile:
    """User-supplied journal language preferences."""

    preferred_terms: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        cleaned: dict[str, str] = {}
        for source, target in self.preferred_terms.items():
            key = source.strip().lower()
            value = target.strip()
            if not key or not value:
                raise ValueError("Journal preferred terms require non-empty source and target.")
            cleaned[key] = value
        object.__setattr__(self, "preferred_terms", cleaned)


class JournalLanguageAgent(BaseTextAgent):
    """Apply user-provided preferred terminology for a target journal."""

    name = "journal_language"
    block_kinds = frozenset({BlockKind.PARAGRAPH, BlockKind.CAPTION})

    def __init__(self, profile: JournalProfile) -> None:
        self.profile = profile
        terms = profile.preferred_terms
        self._terms = dict(terms)
        if terms:
            keys = sorted((re.escape(key) for key in terms), key=len, reverse=True)
            self._pattern: re.Pattern[str] | None = re.compile(
                r"\b(" + "|".join(keys) + r")\b", re.IGNORECASE
            )
        else:
            self._pattern = None

    def review(self, text: str, block: Block) -> ReviewResult:
        if self._pattern is None:
            return ReviewResult(text=text, reasons=(), kind=SuggestionKind.COMPLIANCE)

        reasons: list[str] = []

        def replace(match: re.Match[str]) -> str:
            original = match.group(0)
            replacement = match_case(original, self._terms[original.lower()])
            reasons.append(
                f"Journal style (user-supplied): '{original}' -> '{replacement}'"
            )
            return replacement

        updated = self._pattern.sub(replace, text)
        return ReviewResult(
            text=updated,
            reasons=tuple(dict.fromkeys(reasons)),
            kind=SuggestionKind.COMPLIANCE,
        )

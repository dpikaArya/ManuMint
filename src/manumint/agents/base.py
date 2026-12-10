"""Shared base types for text-editing agents."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from manumint.core.models import Block, BlockKind, Document, Suggestion, SuggestionKind
from manumint.utils.validate import numbers_preserved


def match_case(original: str, replacement: str) -> str:
    """Apply the capitalization pattern of ``original`` to ``replacement``."""
    if original.isupper():
        return replacement.upper()
    if original[:1].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


@dataclass(frozen=True)
class ReviewResult:
    """The outcome of reviewing one block's text."""

    text: str
    reasons: tuple[str, ...]
    kind: SuggestionKind


class TextEditingAgent(Protocol):
    """A deterministic, local text editor used by the editing session."""

    name: str
    block_kinds: frozenset[BlockKind]

    def review(self, text: str, block: Block) -> ReviewResult:
        """Review one block and return possibly revised text with reasons."""
        ...


class BaseTextAgent:
    """Sequential rule engine that emits reviewable whole-block suggestions.

    Subclasses implement :meth:`review`. A suggestion is skipped if it would
    alter numeric tokens, which protects scientific values from accidental edits.
    """

    name = "base"
    block_kinds: frozenset[BlockKind] = frozenset({BlockKind.PARAGRAPH})

    def review(self, text: str, block: Block) -> ReviewResult:
        raise NotImplementedError

    def propose(self, document: Document) -> list[Suggestion]:
        suggestions: list[Suggestion] = []
        for block in document.blocks:
            if block.kind not in self.block_kinds:
                continue
            result = self.review(block.text, block)
            if result.text == block.text:
                continue
            if not numbers_preserved(block.text, result.text):
                continue
            suggestions.append(
                Suggestion(
                    block_index=block.index,
                    kind=result.kind,
                    original=block.text,
                    proposed=result.text,
                    reason="; ".join(dict.fromkeys(result.reasons)),
                    agent=self.name,
                )
            )
        return suggestions

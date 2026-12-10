"""Core data models and agent contracts.

These models define the boundary between the pipeline and its agents. Agents
return suggestions; they never mutate the source document directly.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol


class BlockKind(StrEnum):
    """Structural role of a document block."""

    HEADING = "heading"
    PARAGRAPH = "paragraph"
    CAPTION = "caption"
    TABLE = "table"
    REFERENCE = "reference"


@dataclass
class Block:
    """A structural unit of a manuscript, preserved as close to source as possible.

    ``style_name`` records the source paragraph style (when available) so
    reconstruction can preserve formatting. ``meta`` holds non-essential
    structural hints such as table dimensions or body position.
    """

    kind: BlockKind
    text: str
    index: int
    style_name: str | None = None
    meta: dict[str, object] = field(default_factory=dict)


@dataclass
class Document:
    """A structured, in-memory representation of a manuscript."""

    blocks: list[Block] = field(default_factory=list)
    source_path: str | None = None
    backup_path: str | None = None

    def text(self) -> str:
        """Return the concatenated text of all blocks."""
        return "\n".join(block.text for block in self.blocks)


class SuggestionKind(StrEnum):
    """Category of a proposed change."""

    GRAMMAR = "grammar"
    CLARITY = "clarity"
    CONCISION = "concision"
    COMPLIANCE = "compliance"
    CONSISTENCY = "consistency"


@dataclass(frozen=True)
class Suggestion:
    """A single, reviewable proposed edit with provenance.

    ``original`` and ``proposed`` must differ; ``reason`` explains the edit.
    Suggestions are never applied silently; a review decision is required.
    """

    block_index: int
    kind: SuggestionKind
    original: str
    proposed: str
    reason: str = ""
    agent: str = ""

    def __post_init__(self) -> None:
        if self.original == self.proposed:
            raise ValueError("Suggestion must change the text.")


class ReviewDecision(StrEnum):
    """Author decision for a suggestion."""

    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class Agent(Protocol):
    """Contract every editing/integrity agent implements.

    Agents read a document and return suggestions. They must not mutate the
    input document or perform network I/O.
    """

    name: str

    def propose(self, document: Document) -> Sequence[Suggestion]:
        """Return reviewable suggestions for the document."""
        ...

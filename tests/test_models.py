"""Tests for core data models and agent contracts."""

from __future__ import annotations

import pytest

from manumint.core.models import Block, BlockKind, Document, Suggestion, SuggestionKind


def test_document_text_joins_blocks() -> None:
    doc = Document(
        blocks=[
            Block(BlockKind.HEADING, "Title", 0),
            Block(BlockKind.PARAGRAPH, "Body", 1),
        ]
    )
    assert doc.text() == "Title\nBody"


def test_suggestion_requires_an_actual_change() -> None:
    with pytest.raises(ValueError):
        Suggestion(
            block_index=0,
            kind=SuggestionKind.GRAMMAR,
            original="same",
            proposed="same",
        )


def test_suggestion_keeps_provenance() -> None:
    suggestion = Suggestion(
        block_index=0,
        kind=SuggestionKind.GRAMMAR,
        original="Teh data",
        proposed="The data",
        reason="Spelling",
        agent="proofreading",
    )
    assert suggestion.agent == "proofreading"
    assert suggestion.original != suggestion.proposed

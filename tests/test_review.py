"""Tests for review decisions, diffs, and minimal-intervention warnings."""

from __future__ import annotations

import pytest
from docx_builder import build_sample_docx

from manumint.core.models import (
    Block,
    BlockKind,
    Document,
    ReviewDecision,
    Suggestion,
    SuggestionKind,
)
from manumint.io import DocxManuscript, ingest_docx
from manumint.review import (
    ReviewError,
    ReviewSession,
    assess_suggestion,
    export_accepted,
)


def _document() -> Document:
    return Document(
        blocks=[
            Block(BlockKind.PARAGRAPH, "teh results shows a clear trend.", 0),
            Block(BlockKind.PARAGRAPH, "In order to test this, we utilized 42 samples.", 1),
            Block(BlockKind.PARAGRAPH, "Soil carbon changed with depth.", 2),
        ]
    )


def _suggestions() -> tuple[Suggestion, ...]:
    return (
        Suggestion(
            0,
            SuggestionKind.GRAMMAR,
            "teh results shows a clear trend.",
            "The results show a clear trend.",
            "Spelling and agreement.",
            "proofreading",
        ),
        Suggestion(
            1,
            SuggestionKind.CLARITY,
            "In order to test this, we utilized 42 samples.",
            "To test this, we used 42 samples.",
            "Concise phrasing.",
            "polishing",
        ),
    )


def test_review_render_contains_word_diff_markers() -> None:
    session = ReviewSession(_document(), _suggestions())
    rendered = session.render(0)
    assert "[-teh-]" in rendered
    assert "{+The+}" in rendered
    assert "Rewrite:" in rendered


def test_accept_one_changes_only_that_block() -> None:
    session = ReviewSession(_document(), _suggestions()).accept(0)
    result = session.accepted_document()

    assert result.blocks[0].text == "The results show a clear trend."
    assert result.blocks[1].text == "In order to test this, we utilized 42 samples."
    assert result.blocks[2].text == "Soil carbon changed with depth."


def test_reject_keeps_original_text() -> None:
    session = ReviewSession(_document(), _suggestions()).reject(0)
    result = session.accepted_document()
    assert result.blocks[0].text == "teh results shows a clear trend."


def test_pending_suggestions_are_not_applied() -> None:
    session = ReviewSession(_document(), _suggestions())
    result = session.accepted_document()
    assert result.blocks[0].text == _document().blocks[0].text
    assert result.blocks[1].text == _document().blocks[1].text


def test_original_document_is_not_mutated() -> None:
    document = _document()
    session = ReviewSession(document, _suggestions()).accept(0)
    session.accepted_document()

    assert document.blocks[0].text == "teh results shows a clear trend."
    assert session.document.blocks[0].text == "teh results shows a clear trend."


def test_decide_all_and_summary() -> None:
    session = ReviewSession(_document(), _suggestions()).accept_all()
    summary = session.summary()

    assert summary.total == 2
    assert summary.accepted == 2
    assert summary.rejected == 0
    assert summary.pending == 0


def test_reject_all() -> None:
    session = ReviewSession(_document(), _suggestions()).reject_all()
    assert all(item.decision is ReviewDecision.REJECTED for item in session.items)
    assert session.accepted_document().blocks[0].text == "teh results shows a clear trend."


def test_duplicate_block_suggestions_are_rejected() -> None:
    suggestions = (
        Suggestion(0, SuggestionKind.GRAMMAR, "a b", "a c"),
        Suggestion(0, SuggestionKind.CLARITY, "a b", "a d"),
    )
    with pytest.raises(ReviewError):
        ReviewSession(Document(blocks=[Block(BlockKind.PARAGRAPH, "a b", 0)]), suggestions)


def test_invalid_index_raises() -> None:
    session = ReviewSession(_document(), _suggestions())
    with pytest.raises(ReviewError):
        session.accept(9)


def test_small_grammar_change_is_not_flagged() -> None:
    suggestion = Suggestion(
        0,
        SuggestionKind.GRAMMAR,
        "The results shows a clear trend.",
        "The results show a clear trend.",
    )
    assessment = assess_suggestion(suggestion)
    assert assessment.flagged is False
    assert assessment.change_ratio < 0.35


def test_large_rewrite_is_flagged() -> None:
    suggestion = Suggestion(
        0,
        SuggestionKind.CLARITY,
        "We measured soil carbon at three sites.",
        "Our investigation quantified organic carbon stocks across three distinct field locations.",
    )
    assessment = assess_suggestion(suggestion)
    assert any(flag.code == "large_rewrite" for flag in assessment.flags)


def test_added_content_is_flagged() -> None:
    suggestion = Suggestion(
        0,
        SuggestionKind.CLARITY,
        "Soil carbon was measured at three sites.",
        "Soil carbon was measured at three sites across two seasons and under "
        "contrasting field land uses.",
    )
    assessment = assess_suggestion(suggestion)
    assert any(flag.code == "content_added" for flag in assessment.flags)


def test_sentence_structure_change_is_flagged() -> None:
    suggestion = Suggestion(
        0,
        SuggestionKind.CLARITY,
        "Soil carbon changed.",
        "Soil carbon changed. It increased with depth. The trend was clear.",
    )
    assessment = assess_suggestion(suggestion)
    assert any(flag.code == "sentence_structure_changed" for flag in assessment.flags)


def test_export_accepted_preserves_source(tmp_path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    manuscript = DocxManuscript(source)
    original_bytes = source.read_bytes()
    original_text = "We analyzed 42 soil samples from three sites."
    proposed_text = "We analyzed 42 soil samples from three study sites."
    block = next(block for block in manuscript.document.blocks if block.text == original_text)
    suggestion = Suggestion(
        block.index,
        SuggestionKind.CLARITY,
        original_text,
        proposed_text,
    )
    session = ReviewSession(manuscript.document, (suggestion,)).accept(0)
    destination = tmp_path / "reviewed.docx"

    export_accepted(session, manuscript, destination)

    assert source.read_bytes() == original_bytes
    reviewed = ingest_docx(destination)
    assert any(block.text == proposed_text for block in reviewed.blocks)

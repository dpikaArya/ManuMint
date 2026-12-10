"""Tests for editing modes and agent orchestration."""

from __future__ import annotations

import pytest

from manumint.agents.journal import JournalProfile
from manumint.core.config import EditingMode, ManuMintConfig
from manumint.core.models import Block, BlockKind, Document, SuggestionKind
from manumint.core.session import EditingSession


def _document() -> Document:
    return Document(
        blocks=[
            Block(BlockKind.HEADING, "Introduction", 0),
            Block(BlockKind.PARAGRAPH, "teh results shows a clear trend.", 1),
            Block(BlockKind.PARAGRAPH, "In order to test this, we utilized 42 samples.", 2),
            Block(BlockKind.TABLE, "teh\tdata", 3),
            Block(BlockKind.REFERENCE, "Teh reference entry.", 4),
        ]
    )


def _session(mode: EditingMode, profile: JournalProfile | None = None) -> EditingSession:
    return EditingSession(ManuMintConfig(editing_mode=mode), journal_profile=profile)


def test_proofreading_mode_runs_only_proofreading() -> None:
    result = _session(EditingMode.PROOFREADING).propose(_document())

    assert result.agents == ("proofreading",)
    assert [suggestion.block_index for suggestion in result.suggestions] == [1]
    assert result.suggestions[0].kind is SuggestionKind.GRAMMAR


def test_academic_mode_adds_polishing() -> None:
    result = _session(EditingMode.ACADEMIC_POLISHING).propose(_document())

    assert result.agents == ("proofreading", "polishing")
    by_index = {suggestion.block_index: suggestion for suggestion in result.suggestions}
    assert set(by_index) == {1, 2}
    assert by_index[1].kind is SuggestionKind.GRAMMAR
    assert by_index[2].kind is SuggestionKind.CLARITY
    assert by_index[2].proposed == "To test this, we used 42 samples."


def test_journal_mode_applies_user_supplied_terms() -> None:
    profile = JournalProfile(preferred_terms={"trend": "pattern", "utilized": "used"})
    result = _session(EditingMode.JOURNAL_SPECIFIC, profile).propose(_document())

    assert result.agents == ("proofreading", "polishing", "journal_language")
    by_index = {suggestion.block_index: suggestion for suggestion in result.suggestions}
    assert by_index[1].kind is SuggestionKind.COMPLIANCE
    assert by_index[1].proposed == "The results show a clear pattern."
    assert by_index[2].proposed == "To test this, we used 42 samples."
    assert "journal_language" in by_index[1].agent


def test_journal_mode_requires_a_profile() -> None:
    with pytest.raises(ValueError):
        _session(EditingMode.JOURNAL_SPECIFIC)


def test_modes_are_distinct() -> None:
    proofreading = _session(EditingMode.PROOFREADING)
    academic = _session(EditingMode.ACADEMIC_POLISHING)
    journal = _session(
        EditingMode.JOURNAL_SPECIFIC, JournalProfile(preferred_terms={"trend": "pattern"})
    )

    assert proofreading.agent_names != academic.agent_names
    assert academic.agent_names != journal.agent_names


def test_orchestration_skips_heading_table_and_reference() -> None:
    result = _session(EditingMode.ACADEMIC_POLISHING).propose(_document())
    indices = {suggestion.block_index for suggestion in result.suggestions}
    assert 0 not in indices
    assert 3 not in indices
    assert 4 not in indices


def test_source_document_is_not_mutated() -> None:
    document = _document()
    before = [(block.kind, block.text) for block in document.blocks]
    _session(EditingMode.ACADEMIC_POLISHING).propose(document)
    after = [(block.kind, block.text) for block in document.blocks]
    assert before == after


def test_correct_document_yields_no_suggestions() -> None:
    document = Document(
        blocks=[Block(BlockKind.PARAGRAPH, "Soil carbon varied with depth.", 0)]
    )
    result = _session(EditingMode.ACADEMIC_POLISHING).propose(document)
    assert result.suggestions == ()


def test_session_reports_document_level_integrity() -> None:
    document = Document(
        blocks=[
            Block(BlockKind.PARAGRAPH, "As shown in Figure 2, teh trend is clear.", 0),
            Block(BlockKind.PARAGRAPH, "Soil organic carbon (SOC) was measured.", 1),
            Block(BlockKind.PARAGRAPH, "Soil organic matter (SOC) was also measured.", 2),
        ]
    )
    result = _session(EditingMode.PROOFREADING).propose(document)

    assert result.suggestions
    assert result.integrity.blocking is True
    assert {issue.code.value for issue in result.integrity.issues} >= {
        "abbreviation_conflict",
        "missing_figure_or_table",
    }

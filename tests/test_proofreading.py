"""Tests for the deterministic proofreading agent."""

from __future__ import annotations

import pytest

from manumint.agents.proofreading import ProofreadingAgent
from manumint.core.models import Block, BlockKind, Document, SuggestionKind


def _block(text: str, kind: BlockKind = BlockKind.PARAGRAPH, index: int = 0) -> Block:
    return Block(kind=kind, text=text, index=index)


def _review(text: str, kind: BlockKind = BlockKind.PARAGRAPH) -> tuple[str, tuple[str, ...]]:
    result = ProofreadingAgent().review(text, _block(text, kind))
    return result.text, result.reasons


def test_corrects_common_misspelling() -> None:
    text, reasons = _review("Teh soil samples were collected.")
    assert text == "The soil samples were collected."
    assert any("Spelling" in reason for reason in reasons)


def test_corrects_multiword_misspelling() -> None:
    text, _ = _review("We could of collected more samples.")
    assert text == "We could have collected more samples."


def test_removes_duplicated_word() -> None:
    text, reasons = _review("The the samples were dry.")
    assert text == "The samples were dry."
    assert any("duplicate" in reason for reason in reasons)


def test_keeps_legitimate_repeated_word() -> None:
    text, _ = _review("The samples that that study used were dry.")
    assert "that that" in text


@pytest.mark.parametrize(
    ("original", "expected"),
    [
        ("We observed a increase.", "We observed an increase."),
        ("We reported an result.", "We reported a result."),
        ("We visited a university.", "We visited a university."),
        ("It required an hour.", "It required an hour."),
        ("It required a hour.", "It required an hour."),
        ("We detected a effect.", "We detected an effect."),
    ],
)
def test_article_corrections(original: str, expected: str) -> None:
    text, _ = _review(original)
    assert text == expected


def test_article_and_capitalization_combine() -> None:
    text, _ = _review("a effect was detected.")
    assert text == "An effect was detected."


@pytest.mark.parametrize(
    ("original", "expected"),
    [
        ("The results depend of the method.", "The results depend on the method."),
        ("The model is based off prior work.", "The model is based on prior work."),
        (
            "We computed values in the basis of the model.",
            "We computed values on the basis of the model.",
        ),
        ("The samples were associated to site A.", "The samples were associated with site A."),
    ],
)
def test_preposition_corrections(original: str, expected: str) -> None:
    text, reasons = _review(original)
    assert text == expected
    assert any("Preposition" in reason for reason in reasons)


@pytest.mark.parametrize(
    ("original", "expected"),
    [
        ("We have showed a clear effect.", "We have shown a clear effect."),
        ("The result was showed in Figure 1.", "The result was shown in Figure 1."),
        ("The assay has be repeated.", "The assay has been repeated."),
    ],
)
def test_tense_corrections(original: str, expected: str) -> None:
    text, reasons = _review(original)
    assert text == expected
    assert any("Tense" in reason for reason in reasons)


def test_punctuation_spacing() -> None:
    text, reasons = _review("Samples were fixed ,then analyzed.")
    assert text == "Samples were fixed, then analyzed."
    assert any("Punctuation" in reason for reason in reasons)


def test_plural_subject_agreement() -> None:
    text, reasons = _review("The results shows a clear trend.")
    assert text == "The results show a clear trend."
    assert any("Agreement" in reason for reason in reasons)


def test_capitalizes_paragraph_start() -> None:
    text, _ = _review("soil carbon varied with depth.")
    assert text == "Soil carbon varied with depth."


@pytest.mark.parametrize("text", ["pH was measured at each site.", "p53 expression increased."])
def test_keeps_allowed_lowercase_start(text: str) -> None:
    updated, _ = _review(text)
    assert updated == text


def test_correct_text_is_left_unchanged() -> None:
    text = "Soil carbon varied with depth across all sites."
    updated, reasons = _review(text)
    assert updated == text
    assert reasons == ()


def test_multiple_fixes_merge_into_one_suggestion() -> None:
    document = Document(blocks=[_block("teh results shows the the trend .", index=0)])
    suggestions = ProofreadingAgent().propose(document)

    assert len(suggestions) == 1
    suggestion = suggestions[0]
    assert suggestion.proposed == "The results show the trend."
    assert suggestion.kind is SuggestionKind.GRAMMAR
    assert suggestion.agent == "proofreading"
    assert "Spelling" in suggestion.reason
    assert "Agreement" in suggestion.reason


def test_numbers_are_preserved() -> None:
    document = Document(blocks=[_block("Teh 42 samples had 12.5% carbon.", index=0)])
    suggestion = ProofreadingAgent().propose(document)[0]
    assert "42" in suggestion.proposed
    assert "12.5%" in suggestion.proposed


def test_skips_headings_tables_and_references() -> None:
    document = Document(
        blocks=[
            _block("teh Introduction", BlockKind.HEADING, 0),
            _block("teh\tdata", BlockKind.TABLE, 1),
            _block("Teh reference entry.", BlockKind.REFERENCE, 2),
            _block("teh paragraph.", BlockKind.PARAGRAPH, 3),
        ]
    )
    suggestions = ProofreadingAgent().propose(document)
    assert [suggestion.block_index for suggestion in suggestions] == [3]


def test_does_not_mutate_document() -> None:
    block = _block("teh data.", index=0)
    document = Document(blocks=[block])
    ProofreadingAgent().propose(document)
    assert block.text == "teh data."

"""Tests for the conservative academic polishing agent."""

from __future__ import annotations

from manumint.agents.polishing import PolishingAgent
from manumint.core.models import Block, BlockKind, Document, SuggestionKind


def _block(text: str, kind: BlockKind = BlockKind.PARAGRAPH, index: int = 0) -> Block:
    return Block(kind=kind, text=text, index=index)


def _review(text: str) -> tuple[str, tuple[str, ...]]:
    result = PolishingAgent().review(text, _block(text))
    return result.text, result.reasons


def test_in_order_to_becomes_to() -> None:
    text, reasons = _review("In order to improve clarity, we revised the text.")
    assert text == "To improve clarity, we revised the text."
    assert any("Concision" in reason for reason in reasons)


def test_prior_to_becomes_before() -> None:
    text, _ = _review("Prior to analysis, samples were dried.")
    assert text == "Before analysis, samples were dried."


def test_utilize_becomes_use() -> None:
    text, _ = _review("We utilized standard methods.")
    assert text == "We used standard methods."


def test_majority_of_becomes_most() -> None:
    text, _ = _review("The majority of samples were dry.")
    assert text == "Most samples were dry."


def test_due_to_the_fact_that_becomes_because() -> None:
    text, _ = _review("The assay failed due to the fact that the buffer expired.")
    assert text == "The assay failed because the buffer expired."


def test_correct_text_is_left_unchanged() -> None:
    text = "Soil carbon varied with depth across all sites."
    updated, reasons = _review(text)
    assert updated == text
    assert reasons == ()


def test_skips_tables_and_references() -> None:
    document = Document(
        blocks=[
            _block("Utilize\tPrior to", BlockKind.TABLE, 0),
            _block("Prior to 2020, utilize was common.", BlockKind.REFERENCE, 1),
            _block("We utilize standard methods.", BlockKind.PARAGRAPH, 2),
        ]
    )
    suggestions = PolishingAgent().propose(document)
    assert [suggestion.block_index for suggestion in suggestions] == [2]


def test_suggestion_kind_is_clarity() -> None:
    document = Document(blocks=[_block("Prior to analysis, samples were dried.", index=0)])
    suggestion = PolishingAgent().propose(document)[0]
    assert suggestion.kind is SuggestionKind.CLARITY
    assert suggestion.agent == "polishing"


def test_numbers_are_untouched() -> None:
    document = Document(blocks=[_block("Prior to 2020, we utilized 42 samples.", index=0)])
    suggestion = PolishingAgent().propose(document)[0]
    assert "2020" in suggestion.proposed
    assert "42" in suggestion.proposed

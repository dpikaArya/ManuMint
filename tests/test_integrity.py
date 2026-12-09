"""Tests for Day 6 scientific integrity and consistency checks."""

from __future__ import annotations

from manumint.core.models import Block, BlockKind, Document
from manumint.integrity import (
    IntegrityChecker,
    IssueCode,
    Severity,
    check_change,
    check_document,
)


def _codes(report) -> set[IssueCode]:
    return {issue.code for issue in report.issues}


def _document(*paragraphs: str) -> Document:
    return Document(
        blocks=[
            Block(BlockKind.PARAGRAPH, text, index)
            for index, text in enumerate(paragraphs)
        ]
    )


def test_safe_polish_produces_no_integrity_issues() -> None:
    report = check_change(
        "In order to test this, we utilized 42 samples.",
        "To test this, we used 42 samples.",
    )
    assert report.issues == ()
    assert report.ok is True


def test_numeric_changes_block() -> None:
    report = check_change("We used 42 samples.", "We used 43 samples.")
    assert IssueCode.NUMERIC_CHANGED in _codes(report)
    assert report.blocking is True


def test_unit_changes_block() -> None:
    report = check_change("We added 10 mg NaCl.", "We added 10 g NaCl.")
    assert IssueCode.UNIT_CHANGED in _codes(report)
    assert report.blocking is True


def test_statistical_expression_changes_block() -> None:
    report = check_change(
        "The effect was significant (p < 0.05).",
        "The effect was significant (p > 0.05).",
    )
    assert IssueCode.STAT_CHANGED in _codes(report)
    assert report.blocking is True


def test_numeric_and_author_year_citation_changes_block() -> None:
    numeric = check_change("Prior work [1].", "Prior work [2].")
    author_year = check_change(
        "Prior work (Smith et al., 2020).",
        "Prior work (Smith et al., 2021).",
    )
    assert IssueCode.CITATION_CHANGED in _codes(numeric)
    assert IssueCode.CITATION_CHANGED in _codes(author_year)
    assert numeric.blocking and author_year.blocking


def test_negation_change_is_flagged_without_blocking() -> None:
    report = check_change(
        "The treatment increased growth.",
        "The treatment did not increase growth.",
    )
    assert IssueCode.NEGATION_CHANGED in _codes(report)
    assert report.blocking is False


def test_direction_modal_quantity_and_causal_changes_are_flagged() -> None:
    direction = check_change("The values were higher.", "The values were lower.")
    modality = check_change("This may indicate a trend.", "This will indicate a trend.")
    quantity = check_change("All samples were viable.", "Some samples were viable.")
    causal = check_change(
        "The variable was associated with yield.",
        "The variable caused yield.",
    )
    assert IssueCode.DIRECTION_CHANGED in _codes(direction)
    assert IssueCode.MODALITY_CHANGED in _codes(modality)
    assert IssueCode.QUANTITY_CHANGED in _codes(quantity)
    assert IssueCode.CAUSAL_CHANGED in _codes(causal)
    assert all(not report.blocking for report in (direction, modality, quantity, causal))


def test_significance_language_change_is_flagged() -> None:
    report = check_change(
        "The difference was significant.",
        "The difference was clear.",
    )
    assert IssueCode.SIGNIFICANCE_CHANGED in _codes(report)


def test_plain_results_noun_is_not_treated_as_a_causal_claim() -> None:
    report = check_change(
        "The results show a clear trend.",
        "The findings show a clear trend.",
    )
    assert IssueCode.CAUSAL_CHANGED not in _codes(report)


def test_abbreviation_conflict_is_an_error() -> None:
    document = _document(
        "Soil organic carbon (SOC) was measured.",
        "Soil organic matter (SOC) was also measured.",
    )
    report = check_document(document)
    assert IssueCode.ABBREVIATION_CONFLICT in _codes(report)
    assert report.blocking is True


def test_abbreviation_used_before_definition_is_flagged() -> None:
    document = _document(
        "SOC concentrations increased with depth.",
        "Soil organic carbon (SOC) was measured at all sites.",
    )
    report = check_document(document)
    assert IssueCode.ABBREVIATION_BEFORE_DEFINITION in _codes(report)


def test_abbreviation_defined_but_unused_is_reported() -> None:
    report = check_document(_document("Soil organic carbon (SOC) was measured."))
    assert IssueCode.ABBREVIATION_UNUSED in _codes(report)


def test_term_variants_are_flagged() -> None:
    document = _document("We used a data set from the field.", "The dataset was large.")
    report = check_document(document)
    assert IssueCode.TERM_VARIANT in _codes(report)


def test_missing_figure_or_table_reference_is_an_error() -> None:
    report = check_document(_document("As shown in Figure 2, the trend is clear."))
    assert IssueCode.MISSING_FIGURE_OR_TABLE in _codes(report)
    assert report.blocking is True


def test_duplicate_and_unreferenced_labels_are_flagged() -> None:
    document = Document(
        blocks=[
            Block(BlockKind.PARAGRAPH, "Figure 1 shows the trend.", 0),
            Block(BlockKind.CAPTION, "Figure 1. Soil carbon by site.", 1),
            Block(BlockKind.CAPTION, "Figure 1. Repeated caption.", 2),
            Block(BlockKind.CAPTION, "Table 1. Site properties.", 3),
        ]
    )
    report = check_document(document)
    assert IssueCode.DUPLICATE_FIGURE_OR_TABLE in _codes(report)
    assert IssueCode.UNREFERENCED_FIGURE_OR_TABLE in _codes(report)


def test_valid_figure_reference_passes() -> None:
    document = Document(
        blocks=[
            Block(BlockKind.PARAGRAPH, "Figure 1 shows the trend.", 0),
            Block(BlockKind.CAPTION, "Figure 1. Soil carbon by site.", 1),
        ]
    )
    report = check_document(document)
    assert report.issues == ()


def test_integrity_checker_combines_document_and_suggestion_checks() -> None:
    from manumint.core.models import Suggestion, SuggestionKind

    suggestion = Suggestion(
        block_index=0,
        kind=SuggestionKind.GRAMMAR,
        original="We used 42 samples.",
        proposed="We used 43 samples.",
    )
    report = IntegrityChecker().check_document_and_suggestions(
        _document("Figure 2 is missing."),
        (suggestion,),
    )
    assert IssueCode.NUMERIC_CHANGED in _codes(report)
    assert IssueCode.MISSING_FIGURE_OR_TABLE in _codes(report)
    assert any(issue.severity is Severity.ERROR for issue in report.issues)

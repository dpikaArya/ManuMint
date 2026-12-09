"""Tests for user-supplied journal guideline parsing and compliance checks."""

from __future__ import annotations

import pytest
from docx_builder import build_guideline_docx

from manumint.agents.compliance import ComplianceAgent
from manumint.compliance import (
    CheckStatus,
    GuidelineError,
    RequirementCategory,
    build_checklist,
    format_report,
    load_guideline_text,
    parse_guideline_file,
    parse_guidelines,
)
from manumint.core.config import EditingMode, ManuMintConfig
from manumint.core.models import Block, BlockKind, Document
from manumint.core.session import EditingSession


def _by_category(text: str, category: RequirementCategory):
    requirements = parse_guidelines(text, source="guidelines.txt")
    return next(item for item in requirements if item.category is category)


def _document(
    *,
    abstract: str | None = "Soil carbon changed with depth.",
    keywords: str | None = "soil, carbon, depth",
    include_methods: bool = True,
    include_discussion: bool = True,
    references: tuple[str, ...] = ("[1] Smith J. 2020. Soil carbon dynamics.",),
    body: str = "Soil carbon was measured at three sites.",
) -> Document:
    blocks: list[Block] = [Block(BlockKind.HEADING, "Title", 0)]
    index = 1
    if abstract is not None:
        blocks.append(Block(BlockKind.HEADING, "Abstract", index))
        index += 1
        blocks.append(Block(BlockKind.PARAGRAPH, abstract, index))
        index += 1
    if keywords is not None:
        blocks.append(Block(BlockKind.PARAGRAPH, f"Keywords: {keywords}", index))
        index += 1
    blocks.append(Block(BlockKind.HEADING, "Introduction", index))
    index += 1
    blocks.append(Block(BlockKind.PARAGRAPH, body, index))
    index += 1
    if include_methods:
        blocks.append(Block(BlockKind.HEADING, "Methods", index))
        index += 1
        blocks.append(Block(BlockKind.PARAGRAPH, "Samples were collected.", index))
        index += 1
    blocks.append(Block(BlockKind.HEADING, "Results", index))
    index += 1
    blocks.append(Block(BlockKind.PARAGRAPH, "Carbon increased with depth.", index))
    index += 1
    if include_discussion:
        blocks.append(Block(BlockKind.HEADING, "Discussion", index))
        index += 1
        blocks.append(Block(BlockKind.PARAGRAPH, "The trend was consistent.", index))
        index += 1
    blocks.append(Block(BlockKind.HEADING, "References", index))
    index += 1
    for reference in references:
        blocks.append(Block(BlockKind.REFERENCE, reference, index))
        index += 1
    return Document(blocks=blocks)


def test_parse_extracts_abstract_limit_and_structure() -> None:
    requirement = _by_category(
        "The abstract must not exceed 250 words and should be structured.",
        RequirementCategory.ABSTRACT,
    )
    assert requirement.details["max_words"] == 250
    assert requirement.details["structured"] is True
    assert requirement.details["required"] is True


def test_parse_extracts_keyword_range() -> None:
    requirement = _by_category("Provide 3-6 keywords.", RequirementCategory.KEYWORDS)
    assert requirement.details["min_keywords"] == 3
    assert requirement.details["max_keywords"] == 6


def test_parse_extracts_required_section_list_without_the_word_sections() -> None:
    requirement = _by_category(
        "The manuscript must contain Introduction, Methods, Results, and Discussion.",
        RequirementCategory.HEADINGS,
    )
    assert requirement.details["headings"] == (
        "Introduction",
        "Methods",
        "Results",
        "Discussion",
    )


def test_parse_extracts_spelling_style() -> None:
    requirement = _by_category(
        "Use American English spelling.", RequirementCategory.SPELLING
    )
    assert requirement.details["style"] == "american"


def test_parse_extracts_reference_style() -> None:
    requirement = _by_category(
        "References should follow APA (7th edition) style.",
        RequirementCategory.REFERENCES,
    )
    assert requirement.details["style"] == "apa"


def test_parse_extracts_total_word_limit_not_abstract_limit() -> None:
    requirement = _by_category(
        "Manuscripts must not exceed 5000 words including references.",
        RequirementCategory.WORD_LIMIT,
    )
    assert requirement.details["max_words"] == 5000


def test_unclassified_requirement_is_retained_as_unknown() -> None:
    requirements = parse_guidelines("Blinded review is mandatory for all submissions.")
    assert len(requirements) == 1
    assert requirements[0].category is RequirementCategory.UNKNOWN
    assert requirements[0].recognized is False


def test_descriptive_text_is_ignored() -> None:
    assert parse_guidelines("The journal publishes original research.") == ()


def test_duplicate_requirements_are_deduplicated() -> None:
    text = "Use APA style for references.\nUse APA style for references."
    requirements = parse_guidelines(text)
    assert len(requirements) == 1


def test_load_and_parse_guideline_docx(tmp_path) -> None:
    path = build_guideline_docx(
        tmp_path / "guidelines.docx",
        "The abstract must not exceed 200 words.\nProvide 3-5 keywords.",
    )
    assert "abstract" in load_guideline_text(path).lower()
    requirements = parse_guideline_file(path)
    assert {requirement.category for requirement in requirements} == {
        RequirementCategory.ABSTRACT,
        RequirementCategory.KEYWORDS,
    }


def test_unsupported_guideline_format(tmp_path) -> None:
    path = tmp_path / "guidelines.pdf"
    path.write_text("abstract", encoding="utf-8")
    with pytest.raises(GuidelineError):
        load_guideline_text(path)


def test_missing_guideline_file(tmp_path) -> None:
    with pytest.raises(GuidelineError):
        load_guideline_text(tmp_path / "missing.txt")


def test_abstract_limit_pass_and_fail() -> None:
    requirement = _by_category(
        "The abstract must not exceed 5 words.", RequirementCategory.ABSTRACT
    )
    passing = build_checklist(
        _document(abstract="Soil carbon changed.", keywords=None), (requirement,)
    )
    failing = build_checklist(
        _document(
            abstract="one two three four five six seven eight nine ten eleven",
            keywords=None,
        ),
        (requirement,),
    )
    assert passing.items[0].status is CheckStatus.PASS
    assert failing.items[0].status is CheckStatus.FAIL


def test_structured_abstract_fail() -> None:
    requirement = _by_category(
        "The abstract must be structured.", RequirementCategory.ABSTRACT
    )
    report = build_checklist(_document(abstract="Soil carbon changed."), (requirement,))
    assert report.items[0].status is CheckStatus.FAIL


def test_keyword_count_pass_and_fail() -> None:
    requirement = _by_category("Provide 3-6 keywords.", RequirementCategory.KEYWORDS)
    passing = build_checklist(_document(keywords="soil, carbon, depth"), (requirement,))
    failing = build_checklist(_document(keywords="soil, carbon"), (requirement,))
    assert passing.items[0].status is CheckStatus.PASS
    assert failing.items[0].status is CheckStatus.FAIL


def test_required_headings_pass_and_fail() -> None:
    requirement = _by_category(
        "The manuscript must contain Introduction, Methods, Results, and Discussion.",
        RequirementCategory.HEADINGS,
    )
    passing = build_checklist(_document(), (requirement,))
    failing = build_checklist(_document(include_discussion=False), (requirement,))
    assert passing.items[0].status is CheckStatus.PASS
    assert failing.items[0].status is CheckStatus.FAIL
    assert "Discussion" in failing.items[0].detail


def test_spelling_style_pass_and_fail() -> None:
    requirement = _by_category(
        "Use American English spelling.", RequirementCategory.SPELLING
    )
    passing = build_checklist(_document(body="Soil color was measured."), (requirement,))
    failing = build_checklist(_document(body="Soil colour was measured."), (requirement,))
    assert passing.items[0].status is CheckStatus.PASS
    assert failing.items[0].status is CheckStatus.FAIL


def test_reference_style_pass_and_fail() -> None:
    requirement = _by_category(
        "References must be numbered.", RequirementCategory.REFERENCES
    )
    passing = build_checklist(_document(references=("[1] Smith J. 2020.",)), (requirement,))
    failing = build_checklist(_document(references=("Smith J. 2020.",)), (requirement,))
    assert passing.items[0].status is CheckStatus.PASS
    assert failing.items[0].status is CheckStatus.FAIL


def test_author_year_reference_requires_year() -> None:
    requirement = _by_category(
        "References should follow APA style.", RequirementCategory.REFERENCES
    )
    passing = build_checklist(_document(references=("Smith, J. (2020).",)), (requirement,))
    failing = build_checklist(_document(references=("Smith, J. Soil carbon.",)), (requirement,))
    assert passing.items[0].status is CheckStatus.PASS
    assert failing.items[0].status is CheckStatus.FAIL


def test_word_limit_pass_and_fail() -> None:
    requirement = _by_category(
        "Manuscripts must not exceed 10 words.", RequirementCategory.WORD_LIMIT
    )
    passing_doc = Document(blocks=[Block(BlockKind.PARAGRAPH, "Soil carbon changed.", 0)])
    failing_doc = Document(
        blocks=[
            Block(
                BlockKind.PARAGRAPH,
                "one two three four five six seven eight nine ten eleven",
                0,
            )
        ]
    )
    passing = build_checklist(passing_doc, (requirement,))
    failing = build_checklist(failing_doc, (requirement,))
    assert passing.items[0].status is CheckStatus.PASS
    assert failing.items[0].status is CheckStatus.FAIL


def test_unknown_requirement_is_unverifiable() -> None:
    requirement = parse_guidelines("Blinded review is mandatory.")[0]
    report = build_checklist(_document(), (requirement,))
    assert report.items[0].status is CheckStatus.UNVERIFIABLE
    assert report.ok is True
    assert report.needs_attention is True


def test_compliance_agent_and_report_formatting() -> None:
    agent = ComplianceAgent.from_text("Provide 3-6 keywords.", source="guide.txt")
    report = agent.check(_document())
    assert report.source == "guide.txt"
    assert "KEYWORDS" in format_report(report)
    assert agent.propose(_document()) == ()


def test_session_attaches_compliance_report() -> None:
    agent = ComplianceAgent.from_text("Provide 3-6 keywords.")
    result = EditingSession(
        ManuMintConfig(editing_mode=EditingMode.PROOFREADING),
        compliance_agent=agent,
    ).propose(_document())
    assert result.compliance is not None
    assert result.compliance.items[0].status is CheckStatus.PASS

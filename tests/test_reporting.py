"""Tests for local editing reports and the audit history."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from manumint.agents.compliance import ComplianceAgent
from manumint.core.config import EditingMode, ManuMintConfig
from manumint.core.models import Block, BlockKind, Document
from manumint.core.session import EditingSession
from manumint.reporting import (
    AuditError,
    AuditLog,
    EditingReport,
    build_editing_report,
    format_editing_report,
    reason_categories,
    sha256_text,
)
from manumint.review import ReviewSession


def _document() -> Document:
    return Document(
        blocks=[
            Block(BlockKind.PARAGRAPH, "teh results shows a clear trend.", 0),
            Block(BlockKind.PARAGRAPH, "We utilized 42 samples.", 1),
            Block(BlockKind.PARAGRAPH, "Soil carbon changed with depth.", 2),
        ]
    )


def _pipeline():
    document = _document()
    result = EditingSession(
        ManuMintConfig(editing_mode=EditingMode.PROOFREADING)
    ).propose(document)
    return document, result, ReviewSession(document, result.suggestions)


def test_report_counts_decisions_and_redacts_text() -> None:
    document, result, session = _pipeline()
    session = session.accept(0)
    report = build_editing_report(session, document, result, document_name="paper.docx")

    assert report.document == "paper.docx"
    assert report.mode == EditingMode.PROOFREADING.value
    assert report.counts.total == len(report.suggestions)
    assert report.counts.accepted == 1
    assert report.counts.pending == report.counts.total - 1
    assert report.integrity.errors == len(result.integrity.errors)
    sources = {suggestion.block_index: suggestion for suggestion in result.suggestions}
    for record in report.suggestions:
        source = sources[record.block_index]
        assert record.original_text == ""
        assert record.proposed_text == ""
        assert record.original_sha256 == sha256_text(source.original)
        assert record.proposed_sha256 == sha256_text(source.proposed)
        assert record.original_chars == len(source.original)


def test_report_can_include_text_on_request() -> None:
    document, result, session = _pipeline()
    report = build_editing_report(session, document, result, include_text=True)
    assert any(record.original_text for record in report.suggestions)
    assert any(record.proposed_text for record in report.suggestions)


def test_report_json_roundtrip() -> None:
    document, result, session = _pipeline()
    report = build_editing_report(session, document, result)
    payload = json.loads(report.to_json())
    assert payload["schema"] == "manumint-report/v1"
    assert EditingReport.from_dict(payload) == report


def test_format_report_has_summary_sections() -> None:
    document, result, session = _pipeline()
    text = format_editing_report(build_editing_report(session, document, result))
    assert "ManuMint editing report" in text
    assert "Suggestions:" in text
    assert "By reason:" in text
    assert "Suggestion log:" in text


def test_reason_categories_splits_clauses() -> None:
    assert reason_categories("Spelling: 'teh' -> 'the'; Agreement: plural") == [
        "Spelling",
        "Agreement",
    ]


def test_report_includes_compliance_counts() -> None:
    document = Document(
        blocks=[
            Block(BlockKind.HEADING, "Abstract", 0),
            Block(BlockKind.PARAGRAPH, "Soil carbon changed with depth.", 1),
        ]
    )
    agent = ComplianceAgent.from_text(
        "The abstract must not exceed 250 words and should be structured."
    )
    result = EditingSession(
        ManuMintConfig(editing_mode=EditingMode.PROOFREADING),
        compliance_agent=agent,
    ).propose(document)
    session = ReviewSession(document, result.suggestions)
    report = build_editing_report(session, document, result)
    assert result.compliance is not None
    assert report.compliance is not None
    total = (
        report.compliance.passed
        + report.compliance.failed
        + report.compliance.unverifiable
    )
    assert total == len(result.compliance.items)


def test_audit_log_appends_and_reads_in_order(tmp_path: Path) -> None:
    document, result, session = _pipeline()
    first = build_editing_report(session, document, result)
    second = build_editing_report(session.accept_all(), document, result)

    log = AuditLog(tmp_path / "audit" / "history.jsonl")
    path = log.append(first)
    log.append(second)

    assert path.exists()
    entries = log.read()
    assert len(entries) == 2
    assert entries[0] == first
    assert entries[1] == second
    assert [entry.counts.accepted for entry in log] == [
        first.counts.accepted,
        second.counts.accepted,
    ]


def test_audit_log_missing_file_is_empty(tmp_path: Path) -> None:
    assert AuditLog(tmp_path / "absent.jsonl").read() == ()


def test_audit_log_rejects_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "audit.jsonl"
    path.write_text("not json\n", encoding="utf-8")
    with pytest.raises(AuditError):
        AuditLog(path).read()


def test_audit_log_rejects_unknown_schema(tmp_path: Path) -> None:
    path = tmp_path / "audit.jsonl"
    path.write_text(json.dumps({"schema": "other/v1"}) + "\n", encoding="utf-8")
    with pytest.raises(AuditError):
        AuditLog(path).read()

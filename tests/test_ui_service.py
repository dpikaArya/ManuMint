"""Tests for the UI-agnostic application service."""

from __future__ import annotations

from pathlib import Path

import pytest
from docx import Document as WordDocument
from docx_builder import build_sample_docx

from manumint.ui import formatting, service


def _error_manuscript(path: Path) -> bytes:
    document = WordDocument()
    document.add_paragraph("teh results shows a clear trend.")
    document.save(str(path))
    return path.read_bytes()


def test_save_manuscript_stores_unique_private_copy(tmp_path: Path) -> None:
    root = tmp_path / "ui"
    source = build_sample_docx(tmp_path / "sample.docx").read_bytes()

    first = service.save_manuscript(source, "sample.docx", root=root)
    second = service.save_manuscript(source, "sample.docx", root=root)

    assert first.path.exists()
    assert second.path.exists()
    assert first.path != second.path
    assert first.sha256 == second.sha256
    assert first.path.read_bytes() == source
    assert first.path.parent.name == "uploads"


def test_save_manuscript_rejects_non_docx(tmp_path: Path) -> None:
    with pytest.raises(service.UIServiceError):
        service.save_manuscript(b"not a docx", "notes.txt", root=tmp_path / "ui")


def test_analyze_review_export_and_history_round_trip(tmp_path: Path) -> None:
    root = tmp_path / "ui"
    source = _error_manuscript(tmp_path / "error.docx")
    record = service.save_manuscript(source, "error.docx", root=root)

    bundle = service.analyze(record, service.MODE_PROOFREADING, root=root)

    assert len(bundle.review) >= 1
    bundle = service.accept(bundle, 0)
    assert bundle.summary().accepted == 1

    exported = service.export_reviewed(bundle, root=root)
    assert exported.exists()
    assert exported.parent.name == "outputs"
    assert record.path.read_bytes() == source

    entry = service.record_pass(bundle, root=root, output_path=exported)
    assert entry.accepted == 1
    assert entry.output_name == exported.name

    entries = service.list_history(root=root)
    assert [item.entry_id for item in entries] == [entry.entry_id]
    report = service.read_report(entry, root=root)
    assert report.counts.accepted == 1
    assert service.output_path(entry, root=root) == exported
    assert "ManuMint editing report" in service.format_report_text(report)


def test_export_requires_an_accepted_suggestion(tmp_path: Path) -> None:
    root = tmp_path / "ui"
    record = service.save_manuscript(
        _error_manuscript(tmp_path / "error.docx"), "error.docx", root=root
    )
    bundle = service.analyze(record, service.MODE_PROOFREADING, root=root)
    with pytest.raises(service.UIServiceError):
        service.export_reviewed(bundle, root=root)


def test_accept_all_reject_all_and_reset(tmp_path: Path) -> None:
    root = tmp_path / "ui"
    record = service.save_manuscript(
        _error_manuscript(tmp_path / "error.docx"), "error.docx", root=root
    )
    bundle = service.analyze(record, service.MODE_PROOFREADING, root=root)
    total = len(bundle.review)

    assert service.accept_all(bundle).summary().accepted == total
    assert service.reject_all(bundle).summary().rejected == total
    assert service.reset_all(service.accept_all(bundle)).summary().pending == total


def test_parse_terms_and_analyze_journal_mode(tmp_path: Path) -> None:
    root = tmp_path / "ui"
    terms = service.parse_terms("# comment\ncolor=colour\nanalyze=analyse\n")
    assert terms == (("color", "colour"), ("analyze", "analyse"))

    record = service.save_manuscript(
        build_sample_docx(tmp_path / "sample.docx").read_bytes(),
        "sample.docx",
        root=root,
    )
    bundle = service.analyze(record, service.MODE_JOURNAL, root=root, terms=terms)
    assert bundle.mode_label == service.MODE_JOURNAL
    assert bundle.terms == terms


def test_parse_terms_rejects_invalid_lines() -> None:
    with pytest.raises(service.UIServiceError):
        service.parse_terms("color")


def test_guidelines_and_checklist_rows(tmp_path: Path) -> None:
    root = tmp_path / "ui"
    guideline_path = tmp_path / "guide.txt"
    guideline_path.write_text(
        "The abstract must not exceed 250 words.\n"
        "Use British spelling throughout the manuscript.\n",
        encoding="utf-8",
    )
    guideline = service.save_guidelines(guideline_path.read_bytes(), "guide.txt", root=root)
    rows = service.guideline_rows(guideline)
    assert rows
    assert all(row.text for row in rows)

    record = service.save_manuscript(
        build_sample_docx(tmp_path / "sample.docx").read_bytes(),
        "sample.docx",
        root=root,
    )
    bundle = service.analyze(
        record,
        service.MODE_PROOFREADING,
        root=root,
        guideline=guideline,
    )
    assert bundle.result.compliance is not None
    check_rows = service.compliance_rows(guideline, bundle.document)
    assert check_rows


def test_storage_summary_delete_entry_and_clear(tmp_path: Path) -> None:
    root = tmp_path / "ui"
    record = service.save_manuscript(
        _error_manuscript(tmp_path / "error.docx"), "error.docx", root=root
    )
    bundle = service.analyze(record, service.MODE_PROOFREADING, root=root)
    entry = service.record_pass(service.accept_all(bundle), root=root)

    before = service.storage_summary(root=root)
    assert before["root"] == str(root.resolve())
    assert sum(folder["files"] for folder in before["folders"].values()) >= 2

    assert service.delete_history_entry(entry.entry_id, root=root) is True
    assert service.list_history(root=root) == ()
    assert service.delete_history_entry("missing", root=root) is False

    assert service.clear_local_data(root=root) >= 1
    after = service.storage_summary(root=root)
    assert sum(folder["files"] for folder in after["folders"].values()) == 0


def test_local_benchmark_passes() -> None:
    report = service.run_local_benchmark()
    assert report.total == 12
    assert report.passed == 12
    assert report.all_preserved


def test_marked_sides_escape_manuscript_html() -> None:
    old_html, new_html = formatting.marked_sides(
        "Use <b>x</b> in order to test.",
        "Use <b>x</b> now to test.",
    )
    assert "&lt;b&gt;" in old_html
    assert "mm-del" in old_html
    assert "mm-ins" in new_html


def test_ui_core_layers_do_not_import_streamlit() -> None:
    root = Path(__file__).resolve().parents[1] / "src" / "manumint" / "ui"
    for name in ("__init__.py", "service.py", "formatting.py"):
        source = (root / name).read_text(encoding="utf-8")
        assert "import streamlit" not in source
        assert "from streamlit" not in source

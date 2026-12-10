"""End-to-end test: DOCX in, reviewed DOCX out, report, and audit."""

from __future__ import annotations

import hashlib
from pathlib import Path

from docx import Document as WordDocument

from manumint.core.config import EditingMode, ManuMintConfig
from manumint.core.session import EditingSession
from manumint.evaluation import run_benchmark
from manumint.io import DocxManuscript, ingest_docx
from manumint.reporting import AuditLog, build_editing_report
from manumint.review import ReviewSession, export_accepted


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _build_manuscript(path: Path) -> Path:
    document = WordDocument()
    document.add_heading("Effects of Depth on Soil Carbon", level=0)
    document.add_paragraph("teh results shows a clear trend.")
    document.add_paragraph("We analyzed 42 samples at 37 \u00b0C.")
    document.save(str(path))
    return path


def test_end_to_end_review_export_report_and_audit(tmp_path: Path) -> None:
    source = _build_manuscript(tmp_path / "manuscript.docx")
    source_hash = _sha256(source)

    manuscript = DocxManuscript(source)
    result = EditingSession(
        ManuMintConfig(editing_mode=EditingMode.PROOFREADING)
    ).propose(manuscript.document)
    session = ReviewSession(manuscript.document, result.suggestions).accept_all()

    assert session.summary().accepted >= 1
    target = export_accepted(session, manuscript, tmp_path / "reviewed.docx")
    assert target.exists()
    assert _sha256(source) == source_hash

    reloaded = ingest_docx(target)
    texts = [block.text for block in reloaded.blocks]
    assert "The results show a clear trend." in texts
    assert "We analyzed 42 samples at 37 \u00b0C." in texts

    report = build_editing_report(
        session,
        manuscript.document,
        result,
        document_name=manuscript.source.name,
    )
    assert report.counts.accepted >= 1
    assert report.words.after == report.words.before

    log = AuditLog(tmp_path / "audit.jsonl")
    log.append(report)
    assert log.read() == (report,)

    benchmark = run_benchmark()
    assert benchmark.failed == 0 and benchmark.all_preserved

"""Round-trip and reconstruction preservation tests."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from docx import Document as open_docx
from docx_builder import build_sample_docx

from manumint.core.models import BlockKind, Document
from manumint.io.backup import sha256_file
from manumint.io.docx import DocumentExportError, DocxManuscript, ingest_docx


def _signature(document: Document) -> list[tuple[str, str, str | None]]:
    return [(block.kind.value, block.text, block.style_name) for block in document.blocks]


def test_roundtrip_preserves_structure_text_and_styles(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    original = ingest_docx(source)

    manuscript = DocxManuscript(source)
    output = manuscript.export(tmp_path / "roundtrip.docx")

    reloaded = ingest_docx(output)
    assert _signature(reloaded) == _signature(original)


def test_roundtrip_preserves_run_formatting(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    output = DocxManuscript(source).export(tmp_path / "roundtrip.docx")

    doc = open_docx(str(output))
    paragraphs = {paragraph.text: paragraph for paragraph in doc.paragraphs}

    bold_paragraph = paragraphs["We analyzed 42 soil samples from three sites."]
    bold_runs = [run for run in bold_paragraph.runs if run.bold]
    assert any(run.text == "We analyzed " for run in bold_runs)

    italic_paragraph = paragraphs["Soil carbon is important. It varies with depth and land use."]
    italic_runs = [run for run in italic_paragraph.runs if run.italic]
    assert any(run.text == "Soil carbon is important." for run in italic_runs)


def test_roundtrip_preserves_table_cells(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    output = DocxManuscript(source).export(tmp_path / "roundtrip.docx")

    doc = open_docx(str(output))
    table = doc.tables[0]
    assert table.cell(0, 0).text == "Site"
    assert table.cell(1, 1).text == "12.5"


def test_export_applies_only_the_changed_block(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    manuscript = DocxManuscript(source)
    before_hash = sha256_file(source)

    blocks = list(manuscript.document.blocks)
    target_text = "Soil carbon is important. It varies with depth, land use, and management."
    blocks[3] = replace(blocks[3], text=target_text)
    edited = Document(blocks=blocks, source_path=str(source))

    output = manuscript.export(tmp_path / "edited.docx", edited)
    reloaded = ingest_docx(output)

    assert reloaded.blocks[3].text == target_text
    assert reloaded.blocks[3].style_name == manuscript.document.blocks[3].style_name
    assert reloaded.blocks[2].text == manuscript.document.blocks[2].text
    assert reloaded.blocks[4].text == manuscript.document.blocks[4].text
    assert sha256_file(source) == before_hash


def test_export_can_edit_table_cells(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    manuscript = DocxManuscript(source)

    blocks = list(manuscript.document.blocks)
    table_index = next(
        index for index, block in enumerate(blocks) if block.kind.value == "table"
    )
    blocks[table_index] = replace(blocks[table_index], text="Site\tCarbon\nA\t13.1")
    edited = Document(blocks=blocks, source_path=str(source))

    output = manuscript.export(tmp_path / "edited-table.docx", edited)
    reloaded = ingest_docx(output)
    table = next(block for block in reloaded.blocks if block.kind.value == "table")

    assert table.text == "Site\tCarbon\nA\t13.1"
    assert table.meta["rows"] == 2
    assert table.meta["columns"] == 2


def test_export_refuses_to_overwrite_source(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    with pytest.raises(DocumentExportError):
        DocxManuscript(source).export(source)


def test_export_refuses_existing_destination_without_overwrite(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    existing = tmp_path / "existing.docx"
    existing.write_bytes(b"keep-me")

    manuscript = DocxManuscript(source)
    with pytest.raises(DocumentExportError):
        manuscript.export(existing)

    assert existing.read_bytes() == b"keep-me"
    manuscript.export(existing, overwrite=True)
    assert existing.read_bytes() != b"keep-me"


def test_export_rejects_block_count_change(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    manuscript = DocxManuscript(source)
    edited = Document(blocks=list(manuscript.document.blocks)[:-1])

    with pytest.raises(DocumentExportError):
        manuscript.export(tmp_path / "bad.docx", edited)


def test_export_rejects_block_kind_change(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    manuscript = DocxManuscript(source)
    blocks = list(manuscript.document.blocks)
    blocks[1] = replace(blocks[1], kind=BlockKind.TABLE)

    with pytest.raises(DocumentExportError):
        manuscript.export(tmp_path / "bad.docx", Document(blocks=blocks))


def test_export_rejects_table_shape_change(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    manuscript = DocxManuscript(source)
    blocks = list(manuscript.document.blocks)
    table_index = next(
        index for index, block in enumerate(blocks) if block.kind.value == "table"
    )
    blocks[table_index] = replace(blocks[table_index], text="Site\tCarbon")
    edited = Document(blocks=blocks)

    with pytest.raises(DocumentExportError):
        manuscript.export(tmp_path / "bad.docx", edited)

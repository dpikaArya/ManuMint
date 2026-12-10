"""DOCX ingestion and structural extraction tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from docx_builder import build_sample_docx

from manumint.core.models import BlockKind
from manumint.io.backup import sha256_file
from manumint.io.docx import DocumentIngestError, ingest_docx


def test_ingest_extracts_headings_paragraphs_caption_table_references(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    document = ingest_docx(source)

    kinds = [block.kind for block in document.blocks]
    assert BlockKind.HEADING in kinds
    assert BlockKind.PARAGRAPH in kinds
    assert BlockKind.CAPTION in kinds
    assert BlockKind.TABLE in kinds
    assert BlockKind.REFERENCE in kinds

    titles = [block for block in document.blocks if block.kind is BlockKind.HEADING]
    assert titles[0].text == "Effects of Depth on Soil Carbon"
    assert titles[0].style_name == "Title"

    intro = next(block for block in document.blocks if block.text == "Introduction")
    assert intro.style_name == "Heading 1"


def test_ingest_keeps_paragraph_text_and_style(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    document = ingest_docx(source)

    expected = "We analyzed 42 soil samples from three sites."
    paragraph = next(block for block in document.blocks if block.text == expected)
    assert paragraph.kind is BlockKind.PARAGRAPH
    assert paragraph.style_name == "Normal"


def test_ingest_serializes_table_with_dimensions(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    document = ingest_docx(source)

    table = next(block for block in document.blocks if block.kind is BlockKind.TABLE)
    assert table.text.splitlines()[0] == "Site\tCarbon"
    assert table.meta["rows"] == 2
    assert table.meta["columns"] == 2


def test_ingest_marks_reference_section(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    document = ingest_docx(source)

    references = [block for block in document.blocks if block.kind is BlockKind.REFERENCE]
    assert len(references) == 1
    assert references[0].text.startswith("[1] Smith J.")


def test_ingest_does_not_modify_source(tmp_path: Path) -> None:
    source = build_sample_docx(tmp_path / "manuscript.docx")
    before = sha256_file(source)

    ingest_docx(source)

    assert sha256_file(source) == before


def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(DocumentIngestError):
        ingest_docx(tmp_path / "missing.docx")


def test_wrong_extension_raises(tmp_path: Path) -> None:
    path = tmp_path / "manuscript.txt"
    path.write_text("not a docx", encoding="utf-8")
    with pytest.raises(DocumentIngestError):
        ingest_docx(path)


def test_malformed_docx_raises(tmp_path: Path) -> None:
    path = tmp_path / "broken.docx"
    path.write_bytes(b"this is not a zip package")
    with pytest.raises(DocumentIngestError):
        ingest_docx(path)

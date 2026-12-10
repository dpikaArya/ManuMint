"""DOCX ingestion, structural preservation, and reconstruction.

The reader walks the document body in order so paragraphs and tables keep
their relative positions. Reconstruction edits a fresh copy of the source
document, which preserves styles and formatting that are not explicitly
changed. The source file is never overwritten.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from docx import Document as open_docx
from docx.document import Document as WordDocument
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

from manumint.core.models import Block, BlockKind, Document

_CAPTION_RE = re.compile(
    r"^\s*(?:fig(?:ure)?|table|scheme|plate|chart)\.?\s*(?:s)?\d+[a-z]?\s*[.:)\-\u2013\u2014]",
    re.IGNORECASE,
)
_REFERENCE_HEADINGS = {"references", "reference list", "bibliography", "literature cited"}
_APPENDIX_HEADINGS = {"appendix", "appendices", "supplementary material", "supporting information"}


class DocumentIOError(Exception):
    """Base error for document ingestion and export."""


class DocumentIngestError(DocumentIOError):
    """Raised when a document cannot be read."""


class DocumentExportError(DocumentIOError):
    """Raised when a document cannot be reconstructed or saved."""


@dataclass
class _BlockRef:
    """Link between an extracted block and its source object."""

    kind: BlockKind
    paragraph: Paragraph | None = None
    table: Table | None = None


@dataclass
class _LoadedDocument:
    word: WordDocument
    refs: list[_BlockRef] = field(default_factory=list)
    document: Document = field(default_factory=Document)


def _iter_body(word: WordDocument) -> Iterator[tuple[str, Paragraph | Table]]:
    for child in word.element.body.iterchildren():
        if child.tag == qn("w:p"):
            yield "paragraph", Paragraph(child, word)
        elif child.tag == qn("w:tbl"):
            yield "table", Table(child, word)


def _is_heading(style_name: str | None) -> bool:
    if not style_name:
        return False
    return style_name.startswith("Heading") or style_name in {"Title", "Subtitle"}


def _looks_like_caption(text: str) -> bool:
    return bool(_CAPTION_RE.match(text))


def table_to_text(table: Table) -> str:
    """Serialize a table as rows separated by newlines and cells by tabs."""
    return "\n".join("\t".join(cell.text for cell in row.cells) for row in table.rows)


def _classify(text: str, style_name: str | None, in_references: bool) -> tuple[BlockKind, bool]:
    normalized = text.strip().casefold()
    if _is_heading(style_name):
        if normalized in _REFERENCE_HEADINGS:
            return BlockKind.HEADING, True
        if in_references and normalized in _APPENDIX_HEADINGS:
            return BlockKind.HEADING, False
        return BlockKind.HEADING, in_references
    if in_references:
        return BlockKind.REFERENCE, True
    if _looks_like_caption(text):
        return BlockKind.CAPTION, False
    return BlockKind.PARAGRAPH, False


def _load_docx(path: str | Path) -> _LoadedDocument:
    source = Path(path)
    if not source.exists():
        raise DocumentIngestError(f"File not found: {source}")
    if not source.is_file():
        raise DocumentIngestError(f"Not a file: {source}")
    if source.suffix.lower() != ".docx":
        raise DocumentIngestError(f"Only .docx files are supported: {source}")

    try:
        word = open_docx(str(source))
    except Exception as exc:
        raise DocumentIngestError(f"Could not read DOCX: {source}") from exc

    loaded = _LoadedDocument(word=word)
    in_references = False

    for position, (tag, obj) in enumerate(_iter_body(word)):
        if tag == "table":
            table = obj
            assert isinstance(table, Table)
            block = Block(
                kind=BlockKind.TABLE,
                text=table_to_text(table),
                index=len(loaded.document.blocks),
                style_name=None,
                meta={
                    "body_position": position,
                    "rows": len(table.rows),
                    "columns": len(table.columns),
                },
            )
            loaded.refs.append(_BlockRef(kind=BlockKind.TABLE, table=table))
        else:
            paragraph = obj
            assert isinstance(paragraph, Paragraph)
            style_name = paragraph.style.name if paragraph.style is not None else None
            kind, in_references = _classify(paragraph.text, style_name, in_references)
            block = Block(
                kind=kind,
                text=paragraph.text,
                index=len(loaded.document.blocks),
                style_name=style_name,
                meta={"body_position": position},
            )
            loaded.refs.append(_BlockRef(kind=kind, paragraph=paragraph))
        loaded.document.blocks.append(block)

    loaded.document.source_path = str(source)
    return loaded


def ingest_docx(path: str | Path) -> Document:
    """Read a DOCX into a structured document without modifying the source."""
    return _load_docx(path).document


def _set_paragraph_text(paragraph: Paragraph, text: str) -> None:
    if paragraph.text == text:
        return
    runs = paragraph.runs
    if not runs:
        paragraph.add_run(text)
        return
    runs[0].text = text
    for run in runs[1:]:
        parent = run._element.getparent()
        if parent is not None:
            parent.remove(run._element)


def _set_table_text(table: Table, text: str) -> None:
    lines = text.splitlines()
    if len(lines) != len(table.rows):
        raise DocumentExportError(
            f"Table row count changed ({len(table.rows)} -> {len(lines)}); refusing to export."
        )
    for row, line in zip(table.rows, lines, strict=True):
        values = line.split("\t")
        if len(values) != len(row.cells):
            raise DocumentExportError(
                f"Table column count changed ({len(row.cells)} -> {len(values)}); "
                "refusing to export."
            )
        for cell, value in zip(row.cells, values, strict=True):
            paragraphs = cell.paragraphs
            if not paragraphs:
                continue
            for extra in paragraphs[1:]:
                parent = extra._element.getparent()
                if parent is not None:
                    parent.remove(extra._element)
            _set_paragraph_text(cell.paragraphs[0], value)


class DocxManuscript:
    """A loaded manuscript that can be exported without altering the source.

    The original file is read-only. Exporting rebuilds from a fresh copy of the
    source and applies only the block text that actually changed.
    """

    def __init__(self, source: str | Path) -> None:
        self.source = Path(source)
        self.document = ingest_docx(self.source)

    def export(
        self,
        destination: str | Path,
        edited: Document | None = None,
        *,
        overwrite: bool = False,
    ) -> Path:
        """Write a reconstructed DOCX to ``destination``.

        ``edited`` must keep the same block structure as the ingested document.
        Only changed block text is applied; unchanged structure and formatting
        pass through from the source.
        """
        target_path = Path(destination)
        if target_path.resolve() == self.source.resolve():
            raise DocumentExportError("Refusing to overwrite the source document.")
        if target_path.exists() and not overwrite:
            raise DocumentExportError(f"Destination already exists: {target_path}")

        loaded = _load_docx(self.source)
        target = edited if edited is not None else loaded.document
        if len(target.blocks) != len(loaded.refs):
            raise DocumentExportError(
                f"Block count changed ({len(loaded.refs)} -> {len(target.blocks)}); "
                "refusing to export."
            )

        for position, (block, ref) in enumerate(zip(target.blocks, loaded.refs, strict=True)):
            original = loaded.document.blocks[position]
            if block.kind != original.kind:
                raise DocumentExportError(
                    f"Block {position} changed kind ({original.kind} -> {block.kind})."
                )
            if block.text == original.text:
                continue
            if ref.table is not None:
                _set_table_text(ref.table, block.text)
            elif ref.paragraph is not None:
                _set_paragraph_text(ref.paragraph, block.text)

        target_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            loaded.word.save(str(target_path))
        except Exception as exc:
            raise DocumentExportError(f"Could not save DOCX: {target_path}") from exc
        return target_path

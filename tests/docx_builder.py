"""Synthetic DOCX fixtures for tests (non-confidential)."""

from __future__ import annotations

from pathlib import Path

from docx import Document as WordDocument


def build_sample_docx(path: str | Path) -> Path:
    """Create a small manuscript-like DOCX with headings, formatting, a table, and references."""
    destination = Path(path)
    doc = WordDocument()

    doc.add_heading("Effects of Depth on Soil Carbon", level=0)

    intro = doc.add_paragraph()
    bold_run = intro.add_run("We analyzed ")
    bold_run.bold = True
    intro.add_run("42 soil samples from three sites.")

    doc.add_heading("Introduction", level=1)

    body = doc.add_paragraph()
    italic_run = body.add_run("Soil carbon is important.")
    italic_run.italic = True
    body.add_run(" It varies with depth and land use.")

    doc.add_paragraph("Figure 1. Soil carbon concentration by site.")

    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Site"
    table.cell(0, 1).text = "Carbon"
    table.cell(1, 0).text = "A"
    table.cell(1, 1).text = "12.5"

    doc.add_heading("References", level=1)
    doc.add_paragraph("[1] Smith J. 2020. Soil carbon dynamics. Journal of Soil Science.")

    doc.save(str(destination))
    return destination


def build_guideline_docx(path: str | Path, text: str) -> Path:
    """Create a DOCX guideline file from plain text lines."""
    destination = Path(path)
    doc = WordDocument()
    for line in text.splitlines():
        if line.strip():
            doc.add_paragraph(line)
    doc.save(str(destination))
    return destination

# Day 2 Completion Report — ManuMint

_Date: 2026-12-09_ · _Phase: Day 2 — Manuscript Ingestion & Document Preservation_ · _Status: COMPLETE_

## 1. What Was Created

### DOCX ingestion (`src/manumint/io/docx.py`)
- Body-order reader over `w:p` and `w:tbl` elements, so paragraphs and tables keep relative order.
- Classification into `BlockKind`: `HEADING`, `PARAGRAPH`, `CAPTION`, `TABLE`, `REFERENCE`.
  - Heading detection via paragraph style (`Heading*`, `Title`, `Subtitle`).
  - Caption heuristic for `Figure/Fig./Table/Scheme/Plate/Chart` + number + punctuation.
  - Reference section begins at a references/bibliography heading; appendix-style headings end it.
- Tables serialized as tab-separated cells with newline-separated rows; dimensions stored in `meta`.
- Typed errors: `DocumentIOError`, `DocumentIngestError`, `DocumentExportError`.

### Preservation & export (`DocxManuscript`)
- Reads a fresh copy of the source at export time; unchanged content passes through verbatim.
- Applies only block text that actually changed; paragraph style and first-run formatting retained.
- Table edits validated against original row/column counts.
- Refuses to overwrite the source, refuses existing destinations unless `overwrite=True`, and rejects
  block-count, block-kind, and table-shape changes.

### Backups (`src/manumint/io/backup.py`)
- `create_backup` writes a timestamped copy to `manumint_backups/` (configurable).
- SHA-256 verification of source vs. backup; corrupt/missing sources raise `BackupError`.
- `verify_backup` / `sha256_file` helpers.

### Supporting changes
- `Block` extended with `style_name` and `meta` (backward compatible).
- `manumint.io` public API exports.
- `scripts/docx_tool.py` with `inspect` and `roundtrip` commands.
- Runtime dependency `python-docx>=1.1,<2` (MIT, local, offline).
- README Day 2 usage; architecture IO notes; `.gitignore` for backups and local `.docx` files.

## 2. What Was Tested
Tooling: local venv, editable install, `pytest`, `ruff`, manual script run.

```
35 passed in ~4.7s

tests/test_backup.py         4 passed
tests/test_cli.py            3 passed
tests/test_config.py         5 passed
tests/test_docx_ingest.py    8 passed
tests/test_docx_roundtrip.py 10 passed
tests/test_guards.py         2 passed
tests/test_models.py         3 passed
```

- `ruff check src tests` → **All checks passed.**
- Manual run on synthetic DOCX:
  - `inspect`: 8 blocks — 3 headings, 2 paragraphs, 1 caption, 1 table, 1 reference.
  - `roundtrip`: backup created and verified; 8 blocks preserved.
- Round-trip tests confirm structure/text/style equality, bold/italic run retention, table cells,
  selective editing, source immutability, and malformed/missing-input handling.

## 3. What Remains Incomplete
Day 3–10 (by design): proofreading agent, polishing/modes, local inference + orchestration,
integrity agents, journal compliance, review interface, reporting/evaluation, release.

Known limitations:
- Editing a paragraph preserves first-run formatting; mixed inline formatting in that paragraph is
  collapsed (unchanged paragraphs are untouched).
- Merged table cells serialize with repeated text.
- Only `.docx` is supported.

## 4. Estimated Free-Model Capacity Used
- Usage quotas are not exposed by the CLI; 0 provider credentials configured.
- Work used local commands, local Python libraries, and local tests only.
- No paid service was invoked; no manuscript content left the machine.

## 5. Exact Instruction To Resume (Day 3)
Paste this to continue:

> Proceed with DAY 3 only. Implement the local grammar and proofreading agent: spelling, punctuation,
> grammar, articles, prepositions, subject-verb agreement, tense, and sentence-construction checks
> using free, locally executable tooling (e.g., LanguageTool where license permits, plus deterministic
> rules). Emit reviewable suggestions rather than silent rewrites, keep correct sentences unchanged,
> and produce before/after comparisons. Add curated regression tests (including no-change cases).
> Keep all processing local and free; add no paid services or API keys. Run tests, then update
> CHANGELOG.md, PROJECT_STATUS.md, and DAY_COMPLETION_REPORT.md. Do not start Day 4.

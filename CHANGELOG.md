# Changelog

All notable changes to ManuMint are documented here. Format loosely follows Keep a Changelog.

## [Unreleased]

### Added — Day 2 (Manuscript Ingestion & Document Preservation)
- `manumint.io.docx`: body-order DOCX reader extracting headings, paragraphs, captions, tables,
  and reference sections into core `Block`/`Document` models.
- `DocxManuscript`: reconstruction/export from a fresh source copy; only changed block text is
  applied, preserving paragraph styles, table structure, and run formatting.
- Safety guarantees: never overwrite the source, refuse destination collisions unless `overwrite=True`,
  reject block-count/kind/table-shape changes before saving.
- `manumint.io.backup`: timestamped, SHA-256-verified backups with a default `manumint_backups/` folder.
- `scripts/docx_tool.py`: local `inspect` and `roundtrip` commands.
- Tests: ingestion, formatting-preserving round-trip, table edits, backup integrity, malformed input.
- Dependency: `python-docx>=1.1,<2` (MIT, local, offline).
- Extended `Block` with `style_name` and `meta` for structural hints.

### Added — Day 1 (Foundation & Architecture)
- Initial repository layout (`src/manumint`, `docs`, `tests`, `scripts`).
- `pyproject.toml` (setuptools, ruff, pytest config) and console entry `manumint`.
- Runtime/dev requirements (no paid or network SDK dependencies).
- Documentation: README, 10-day roadmap, architecture, agent responsibility map/data flow,
  coding & testing standards, environment & free-model assessment.
- Core contracts: `EditingMode`, `PrivacyConfig` (network forbidden), `ModelConfig` (local runtime),
  `ManuMintConfig` (minimal intervention default).
- Core models: `Block`, `Document`, `Suggestion`, `ReviewDecision`, `Agent` protocol.
- CLI exposing version, editing mode, and local-only privacy statement.
- Test harness: config, models, CLI, and free/local guard tests.
- `PROJECT_STATUS.md`, `CHANGELOG.md`, `DAY_COMPLETION_REPORT.md`.

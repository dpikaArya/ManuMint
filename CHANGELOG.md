# Changelog

All notable changes to ManuMint are documented here. Format loosely follows Keep a Changelog.

## [Unreleased]

### Added — Day 4 (Academic Polishing & Editing Modes)
- `manumint.agents.polishing.PolishingAgent`: conservative clarity/concision rules
  (`in order to` → `to`, `prior to` → `before`, `utilize` → `use`, and similar).
- `manumint.agents.journal`: `JournalProfile` + `JournalLanguageAgent` applying only
  user-supplied preferred terminology (no invented requirements).
- `manumint.core.session`: `EditingSession` with three distinct modes — proofreading,
  academic polishing, journal-specific — and `EditingResult`.
- Orchestration composes agents sequentially per block, merges reasons, and rejects
  suggestions that alter numeric tokens or bracketed citations.
- Tests: polishing behavior, mode composition, journal profile requirement, source immutability.
- `scripts/proofread.py`: read-only local mode runner with before/after diffs.

### Added — Day 3 (Grammar & Proofreading Agent)
- `manumint.agents.proofreading.ProofreadingAgent`: deterministic, local, high-precision rules
  for spelling, repeated words, a/an articles, prepositions, tense, plural agreement,
  punctuation spacing, and paragraph-start capitalization.
- `manumint.agents.base`: shared `BaseTextAgent` contract, `ReviewResult`, and numeric guard.
- `manumint.utils.compare`: word-level inline diff and before/after rendering.
- `manumint.utils.validate`: numeric and bracketed-citation preservation helpers.
- Skips headings, tables, and reference lists; correct sentences produce no suggestion.
- Tests: curated grammar cases, no-change cases, number preservation, protected blocks.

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

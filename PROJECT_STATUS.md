# Project Status — ManuMint

_Last updated: Day 2 complete._

## Current Phase
**Day 2 — Manuscript Ingestion & Document Preservation: COMPLETE.**
Day 3 has NOT been started (per instruction).

## Completed
- **Day 1:** repository, packaging, architecture/roadmap/standards, config/privacy contracts,
  core models, CLI, and test harness.
- **Day 2:** local DOCX ingestion and preservation.
  - Body-order extraction of headings, paragraphs, captions, tables, and reference sections.
  - `DocxManuscript` reconstruction from a fresh source copy; only changed text applied.
  - Source is never modified or overwritten; destination collisions refused by default.
  - Timestamped, SHA-256-verified backups (`manumint_backups/` by default).
  - Round-trip preserves structure, styles, and run formatting.
  - Structural-change guards (block count/kind, table shape) before export.
  - `scripts/docx_tool.py` (`inspect`, `roundtrip`) for local use.
  - Dependency: `python-docx>=1.1,<2` (MIT, local).

## Test Status (Day 2)
- `pytest`: **35 passed**.
- `ruff check src tests`: **All checks passed.**
- Manual `inspect`/`roundtrip` on a synthetic DOCX: 8 blocks preserved; backup verified.

## Pending (next phases)
- Day 3: local proofreading agent (grammar/spelling/punctuation suggestions).
- Day 4: academic polishing + three editing modes behavior.
- Day 5: local inference + lightweight orchestration (offline).
- Day 6: integrity & consistency agents.
- Day 7: journal compliance agent (user-provided guidelines only).
- Day 8: review interface + minimal-intervention validation.
- Day 9: reporting/evaluation/benchmarking + audit history.
- Day 10: integration/validation/release.

## Known Issues / Limitations
- When a paragraph's text is edited, formatting is preserved from the first run; mixed inline
  formatting within that paragraph is collapsed. Unchanged paragraphs/tables pass through untouched.
- Merged table cells serialize with repeated text (python-docx cell view); table shape is validated.
- Only `.docx` is supported (not legacy `.doc`/`.rtf`).
- Free/paid status of hosted OpenCode models is not fully verifiable from the CLI; only
  confirmed-free models are acceptable. No paid fallback is enabled.
- Python 3.14 works with python-docx 1.2.0 / lxml 6.2.1; keep version pins when adding deps.

## Privacy / Cost Posture
- Local-only design enforced by config contract and guard tests.
- No paid services, API keys, or network SDKs in requirements or source.
- DOCX processing uses local libraries only; no manuscript content leaves the machine.

## How to Resume
See the "Resume Instructions" section in `DAY_COMPLETION_REPORT.md`.

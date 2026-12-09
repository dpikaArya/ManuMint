# Project Status — ManuMint

_Last updated: Day 4 complete._

## Current Phase
**Days 3–4 — Proofreading, Academic Polishing & Editing Modes: COMPLETE.**
Day 5 has NOT been started (per instruction).

## Completed
- **Day 1:** repository, packaging, architecture/roadmap/standards, config/privacy contracts,
  core models, CLI, and test harness.
- **Day 2:** local DOCX ingestion/preservation, verified backups, structural round-trip,
  safe export, and CLI helper.
- **Day 3:** deterministic local proofreading — spelling, repeated words, a/an articles,
  preposition and tense fixes, plural subject-verb agreement, punctuation spacing,
  paragraph-start capitalization. Skips headings/tables/references; rejects edits that
  change numbers. Word-level before/after diff utility.
- **Day 4:** conservative academic polishing (`in order to`→`to`, `prior to`→`before`,
  `utilize`→`use`, etc.) and three editing modes via `EditingSession`:
  `proofreading`, `academic_polishing`, `journal_specific`.
  Journal mode applies **only user-supplied preferred terminology** (`JournalProfile`);
  it never invents journal requirements. Suggestions that alter numbers or bracketed
  citations are dropped. Orchestration is sequential per block and read-only.

## Test Status (Day 4)
- `pytest`: **83 passed**.
- `ruff check src tests`: **All checks passed.**
- Manual `scripts/proofread.py` run on synthetic DOCX: proofreading and academic modes
  produced expected suggestions with before/after diffs; source unchanged.

Per-file test counts: backup 4, cli 3, compare 3, config 5, docx_ingest 8,
docx_roundtrip 10, guards 2, models 3, polishing 9, proofreading 28, session 8.

## Pending (next phases)
- Day 5: local inference + lightweight orchestration (offline).
- Day 6: integrity & consistency agents.
- Day 7: journal compliance agent (user-provided guidelines parsing and checklist).
- Day 8: review interface + minimal-intervention validation.
- Day 9: reporting/evaluation/benchmarking + audit history.
- Day 10: integration/validation/release.

## Known Issues / Limitations
- Proofreading/polishing are deterministic rule engines (not a full grammar model);
  LanguageTool was intentionally not bundled to avoid Java downloads/network setup.
  A local LanguageTool backend can be added later behind the agent contract.
- Polishing edits are intentionally limited to a high-precision phrase list; they are
  suggestions, not exhaustive rewrites.
- A paragraph edit preserves formatting from its first run (mixed inline formatting in an
  edited paragraph collapses). Unchanged paragraphs/tables pass through untouched.
- `journal_specific` mode needs an explicit `JournalProfile`; guideline-document parsing
  and compliance checklists arrive in Day 7.
- Only `.docx` is supported.
- Free/paid status of hosted OpenCode models is not fully verifiable from the CLI; only
  confirmed-free models are acceptable. No paid fallback is enabled.

## Privacy / Cost Posture
- Local-only design enforced by config contract and guard tests.
- No paid services, API keys, or network SDKs in requirements or source.
- No LanguageTool download, no external server, no manuscript transmission.
- Repository holds synthetic/non-confidential fixtures only.

## How to Resume
See the "Resume Instructions" section in `DAY_COMPLETION_REPORT.md`.

# Project Status — ManuMint

_Last updated: Day 6 complete._

## Current Phase
**Days 5–6 — Local AI Integration + Scientific Integrity & Consistency: COMPLETE.**
Day 7 has NOT been started (per instruction).

## Completed
- **Day 1:** repository, packaging, architecture/roadmap/standards, config/privacy contracts,
  core models, CLI, and test harness.
- **Day 2:** local DOCX ingestion/preservation, verified backups, structural round-trip,
  safe export, and CLI helper.
- **Day 3:** deterministic local proofreading — spelling, repeated words, a/an articles,
  preposition and tense fixes, plural subject-verb agreement, punctuation spacing,
  paragraph-start capitalization. Skips headings/tables/references.
- **Day 4:** conservative academic polishing and three editing modes via `EditingSession`;
  journal mode applies only user-supplied terminology.
- **Day 5:** local AI integration — hardware assessment (CPU/memory/optional GPU), conservative
  model-size recommendation, installed-model selection, loopback-only `OllamaRuntime`, local
  `CommandRuntime`, optional `LocalModelAgent`, and graceful degradation when no model is
  configured. `scripts/local_check.py` inspects hardware, models, and optional generation.
- **Day 6:** `manumint.integrity` — blocking numeric/unit/statistic/citation preservation,
  meaning-alteration flags (negation, direction, modality, quantity, causality, significance),
  abbreviation conflicts, term variants, and figure/table reference checks. `EditingSession`
  now attaches `integrity`, `rejected`, and `notes` to `EditingResult`.
  `scripts/integrity_check.py` produces a read-only report.

## Test Status (Day 6)
- `pytest`: **142 passed**.
- `ruff check src tests scripts`: **All checks passed.**
- Mocked local runtimes keep automated tests fully offline.

Per-file test counts: backup 4, cli 3, compare 3, config 7, docx_ingest 8, docx_roundtrip 10,
guards 2, hardware 5, integrity 17, local_model 11, models 3, polishing 9, proofreading 28,
runtime 17, session 9, validate 6.

## Manual Validation (Day 5–6)
- Hardware: Windows, 4 CPU cores, 15.8 GB RAM, no GPU detected; recommended medium (~8B) tier.
- Ollama models found: `qwen2.5-coder:7b`, `nomic-embed-text:latest`, `llama3.2:latest`;
  suggested in-budget model: `qwen2.5-coder:7b`.
- Real local generation with `llama3.2:latest` succeeded on a synthetic prompt.
- Full `EditingSession(use_local_model=True)` ran offline, added `local_model`, preserved `42`,
  and reported no integrity issues.
- `scripts/integrity_check.py` on a synthetic DOCX detected an abbreviation conflict, a missing
  figure reference, and an unreferenced caption.

## Pending (next phases)
- Day 7: journal compliance agent (user-provided guideline parsing + checklist).
- Day 8: review interface + minimal-intervention validation and apply/export gating.
- Day 9: reporting/evaluation/benchmarking + audit history.
- Day 10: integration/validation/release.

## Known Issues / Limitations
- Deterministic proofreading/polishing are high-precision rule engines, not full grammar models;
  LanguageTool was intentionally not bundled to avoid Java downloads/network setup.
- Local model quality/speed depends on the installed model and CPU/GPU; CPU-only generation is
  slower. The local model is opt-in and every revision remains a suggestion.
- Meaning checks are conservative heuristics (warnings); they highlight likely changes for
  review, not semantic proof.
- Integrity document checks rely on textual captions; uncaptioned tables are not inferred.
- A paragraph edit preserves formatting from its first run (mixed inline formatting in an
  edited paragraph collapses). Unchanged paragraphs/tables pass through untouched.
- `journal_specific` mode needs an explicit `JournalProfile`; guideline-document parsing and
  compliance checklists arrive in Day 7.
- Only `.docx` is supported.
- Export gating from `IntegrityReport` is not yet wired to the review/apply UI (Day 8).

## Privacy / Cost Posture
- Local-only design enforced by config contract, loopback endpoint guard, and guard tests.
- No paid services, API keys, or remote inference in requirements or source.
- No model downloads; the local model must already be installed by the user.
- No manuscript content leaves the machine; Ollama traffic is loopback-only.
- Repository holds synthetic/non-confidential fixtures only.

## How to Resume
See the "Resume Instructions" section in `DAY_COMPLETION_REPORT.md`.

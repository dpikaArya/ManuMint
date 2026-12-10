# Project Status — ManuMint

_Last updated: Day 10 complete; v0.1.0 release candidate._

## Current Phase
**Days 9–10 — Reporting/Evaluation/Benchmarking + Integration/Validation/Release: COMPLETE.**
The 10-day roadmap is complete for the deterministic local pipeline.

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
- **Day 5:** local AI integration — hardware assessment, conservative model recommendation,
  loopback-only `OllamaRuntime`, local `CommandRuntime`, optional `LocalModelAgent`, and
  graceful degradation. `scripts/local_check.py` inspects hardware/models/generation.
- **Day 6:** `manumint.integrity` — blocking numeric/unit/statistic/citation preservation,
  meaning-alteration flags, abbreviation/term consistency, and figure/table reference checks.
  `scripts/integrity_check.py` produces a read-only report.
- **Day 7:** `manumint.compliance` — local `.txt`/`.md`/`.docx` guideline ingestion, conservative
  requirement extraction, and traceable checklists for abstract, headings, keywords, spelling,
  references, and word limits. Unclassified requirements remain `UNKNOWN`/unverifiable.
  `ComplianceAgent` attaches `EditingResult.compliance`; `scripts/compliance_check.py` reports.
- **Day 8:** `manumint.review` — word-level diff, immutable per-suggestion accept/reject,
  minimal-intervention rewrite flags, source-preserving accepted-document construction, and
  `scripts/review.py` for interactive/non-interactive review and accepted-only DOCX export.
- **Day 9:** `manumint.reporting` — local editing reports, decision/integrity/compliance
  counts, word metrics, privacy-preserving redaction, and append-only JSONL `AuditLog`.
  `manumint.evaluation` — synthetic 12-case dataset, deterministic benchmark runner, accuracy,
  false-positive/negative, change-ratio, and integrity-preservation metrics.
  `scripts/report.py`, `scripts/benchmark.py`, and `scripts/audit_history.py` added; `review.py`
  can write reports and audit entries.
- **Day 10:** end-to-end DOCX → review → export → re-ingest test, report/audit integration,
  configuration cleanup, and release documentation for v0.1.0.

## Test Status (Day 10)
- `pytest`: **198 passed**.
- `ruff check src tests scripts`: **All checks passed.**
- Mocked local runtimes keep automated tests fully offline.

Per-file test counts: backup 4, cli 3, compare 3, compliance 23, config 7, docx_ingest 8,
docx_roundtrip 10, e2e 1, evaluation 8, guards 2, hardware 5, integrity 17, local_model 11,
models 3, polishing 9, proofreading 28, reporting 10, review 14, runtime 17, session 9,
validate 6.

## Manual Validation (Day 9–10)
- `python scripts/benchmark.py --strict` reports 12/12 passing, 0 false positives, 0 false
  negatives, and 12/12 integrity preservation.
- `python scripts/report.py` writes a redacted JSON report; `--include-text` keeps text.
- `python scripts/audit_history.py` reads JSONL history and rejects malformed records.
- End-to-end test confirms an accepted edit reaches the exported DOCX while the source file
  hash is unchanged and units/numbers survive.

## Pending (next phases)
- Optional external validation of checks against a broader anonymized corpus.
- Optional local-model evaluation runs (dataset and metrics are in place).
- Post-0.1.0 improvements: richer grammar coverage, full-document style modeling, and
  paragraph-level formatting preservation when runs are mixed.

## Known Issues / Limitations
- Deterministic proofreading/polishing are high-precision rule engines, not full grammar models;
  LanguageTool was intentionally not bundled to avoid Java downloads/network setup.
- Local model quality/speed depends on the installed model and CPU/GPU; CPU-only generation is
  slower. The local model is opt-in and every revision remains a suggestion.
- Meaning checks are conservative heuristics (warnings); they highlight likely changes for
  review, not semantic proof.
- Integrity document checks rely on textual captions; uncaptioned tables are not inferred.
- Compliance parsing is deliberately conservative and line/statement based. Guidelines that
  require complex tables or prose interpretation may produce `UNKNOWN`/unverifiable rows and
  must be reviewed manually.
- Spelling checks use a small local US/UK variant list; reference checks are format heuristics,
  not full bibliographic validators.
- A paragraph edit preserves formatting from its first run (mixed inline formatting in an
  edited paragraph collapses). Unchanged paragraphs/tables pass through untouched.
- `journal_specific` mode still needs an explicit `JournalProfile`; `--guidelines` supplies a
  compliance checklist, not automatic terminology rewriting.
- Review currently accepts one suggestion per block. The editing session already merges agents
  per block, so this matches the pipeline.
- Document-level integrity findings and guideline failures are displayed for review; suggestion
  safety blocks are enforced before suggestions reach the review list.

## Privacy / Cost Posture
- Local-only design enforced by config contract, loopback endpoint guard, and guard tests.
- No paid services, API keys, or remote inference in requirements or source.
- No model downloads; the local model must already be installed by the user.
- No manuscript or guideline content leaves the machine; Ollama traffic is loopback-only.
- Repository holds synthetic/non-confidential fixtures only.

## How to Resume
See the "Resume Instructions" section in `DAY_COMPLETION_REPORT.md`.

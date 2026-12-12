# Changelog

All notable changes to ManuMint are documented here. Format loosely follows Keep a Changelog.

## [Unreleased]

### Added
- Generic rule-based, context-aware grammar intelligence in `src/manumint/agents/proofreading.py` (agreement, pronoun case, verb form, confusables incl. its/it's/who's/whose/their-there/than-then, lay/lie, neither/everyone agreement, fewer/less, comma-splice/however, dangling-modifier warning) with structured `analyze_findings()` / `review_text()` APIs.
- Permanent grammar benchmark Case 001 (`tests/fixtures/grammar/benchmark_case_001.json`, 20 annotated errors across the 14 requested categories) and evaluator (`src/manumint/evaluation/grammar_benchmark.py`, `scripts/grammar_benchmark.py`) reporting TP/FP/FN/precision/recall/F1.
- Grammar benchmark/generalisation tests (`tests/test_grammar_benchmark.py`).

### Notes
- Benchmark fixture is reference data only; the engine detects errors generically (no hardcoded passage matches). Local-only processing; no paid/cloud APIs.


### Added - Self-learning & continuous quality improvement (foundation upgrade)
- Extended local SQLite learning store (`manumint.learning.store`) to schema v2 with tables for
  author preferences, accepted/rejected/modified corrections, recurring error patterns,
  terminology/journal preferences, learning history, model configuration history, and benchmark results.
- Feedback capture now records suggestion-level decisions from Quick Text and Document Mode (no full
  manuscript/passage storage; local only).
- Learned preferences can suppress consistently rejected suggestions and apply learned replacements.
- Added independent final validation/quality gate (`manumint.learning.validation`) that rechecks the
  full corrected manuscript (grammar/structure/integrity signals) and reports PASS/REVIEW REQUIRED/FAIL.
- Added **ManuMint Intelligence Centre** in Streamlit: profile, patterns, corrections, learning history,
  benchmark results/recording, backup/export/reset controls, and feedback deletion.
- Added tests for learning store and validation/quality gate; full regression suite passing.


### Added - Quick Text Mode & two-mode homepage
- Redesigned homepage as the first screen with two equally prominent options: **Quick Text Mode**
  (paste text, instant grammar check) and **Document Mode** (full DOCX manuscript evaluation).
- New `Quick Text` section: large text editor, word/character count, Clear/Check Grammar/Reset
  controls, editing-mode selector (Proofreading, Academic Polishing, Journal Compliance).
- Quick Text grammar evaluation runs locally through the same `EditingSession` pipeline used by
  Document Mode (proofreading, polishing, journal terminology, integrity checks).
- Per-suggestion review in Quick Text: original/proposed diff, reason, category, confidence and
  uncertainty, accept/reject/pending decisions, accept/reject/reset all.
- Copy/export corrected text as `.txt` or `.docx` with preserved paragraph breaks and Unicode.
- Final validation independently rechecks corrected text and reports sentences evaluated, issues
  detected, corrections accepted, remaining unresolved issues, sentence-structure warnings, and
  status (PASS / REVIEW REQUIRED / FAIL). PASS is not issued when unresolved grammar errors remain.
- Local learning integration (`manumint.learning.store`): SQLite feedback DB stores suggestion
  decisions (accepted/rejected/modified) only - not full pasted passages. Future checks can
  suppress consistently rejected suggestions and apply learned preferred replacements.
- Quick Text supports long scientific passages via configurable limits and safe chunking.
- Tests added for quick text analysis, paragraphs, long passages, abbreviations/citations/numbers,
  Unicode, accept/reject/reset, learning suppression, export, final validation, and no-network guard.
- UI smoke tests updated for Home first-screen two-mode navigation and Quick Text flow.


### Added — Local Streamlit UI
- Five-section browser interface at `http://localhost:8501`: New Manuscript, Manuscript Editor,
  Journal Guidelines, Quality Assessment, and Reports & History.
- `manumint.ui.service`: UI-agnostic adapter for private upload storage, analysis, immutable
  accept/reject decisions, accepted-only DOCX export, reports, history, guideline checklist
  previews, benchmark execution, storage inspection, and deletion.
- `manumint.ui.formatting`: HTML-escaped word-level diff highlighting and display helpers.
- `manumint.ui.streamlit_app` plus root `app.py` and `scripts/run_ui.py`; `.streamlit/config.toml`
  binds to localhost and disables usage statistics.
- Local workspace under `data/runtime/ui_workspace/` with `uploads/`, `guidelines/`, `outputs/`,
  `history/`; original uploads are never overwritten.
- Journal compliance mode can attach guideline files and `SOURCE=TARGET` terminology pairs.
- Reports & History can download JSON reports and reviewed DOCX files, delete one entry, or clear
  all app-managed UI data.
- Tests: `tests/test_ui_service.py` (12) and `tests/test_ui_app.py` (4) using
  `streamlit.testing.v1.AppTest`; full suite now 214 passing.
- Dependency: `streamlit>=1.40,<2` (Apache-2.0, local server).

### Added — Day 10 (Integration, Validation & Release)
- End-to-end test covering DOCX ingestion, review decisions, accepted-only export,
  re-ingestion, report/audit generation, and the regression benchmark.
- `tests/test_e2e.py` verifies the source DOCX hash is unchanged and preserved units survive.
- Documentation updated for reporting, benchmarking, audit history, and release status.

### Added — Day 9 (Reporting, Evaluation & Benchmarking)
- `manumint.reporting` package: `EditingReport`, `SuggestionRecord`, `DecisionCounts`,
  `IntegrityCounts`, `ComplianceCounts`, `WordMetrics`, `build_editing_report`,
  `format_editing_report`, and `AuditLog` (append-only local JSONL).
- Reports record accepted/rejected/pending counts, reason categories, minimal-intervention
  change ratios, integrity outcomes, optional compliance outcomes, and before/after word metrics.
- Privacy-preserving defaults: suggestion text is redacted; SHA-256 hashes and character
  lengths are always stored. `include_text` opts in explicitly.
- `manumint.evaluation` package: `BenchmarkCase`, `CaseResult`, `BenchmarkReport`,
  `run_benchmark`, and a synthetic 12-case dataset shipped with the package.
- Benchmark metrics: exact-match accuracy, false positives, false negatives, mismatches,
  mean change ratio, and integrity preservation (numbers, units, statistics, citations).
- `scripts/benchmark.py` (optional `--strict`, `--json`, `--dataset`) and
  `scripts/audit_history.py` for local inspection.
- `scripts/report.py` for standalone JSON reports; `scripts/review.py` gained `--report`,
  `--audit`, `--report-text`, and `--audit-text`.
- Tests: report construction/redaction/round-trip, audit append/read/validation, dataset
  validation, benchmark regressions, and end-to-end behavior.

### Changed — configuration cleanup
- Removed the unused `PrivacyConfig.require_local_runtime` flag; `allow_network` remains the
  enforced privacy contract.
- Deduplicated repeated unit tokens in `manumint.utils.validate`.
- `requirements.txt` and `requirements-dev.txt` now defer to `pyproject.toml` as the single
  source of dependencies.

### Added — Day 8 (Author Review & Minimal-Intervention Validation)
- `manumint.review` package: `ReviewSession`, `ReviewItem`, `ReviewSummary`,
  `RewriteAssessment`, `RewriteFlag`, and `assess_suggestion`.
- Word-level before/after diff rendering; immutable per-suggestion accept/reject decisions.
- `accepted_document()` applies only accepted suggestions to a fresh document copy; the source
  object and original DOCX are never mutated.
- Minimal-intervention flags for broad rewrites, added content, removed content, and
  sentence-structure changes.
- `export_accepted()` reuses the preservation-aware DOCX exporter.
- `scripts/review.py`: non-interactive or interactive review, optional guideline checklist,
  and accepted-only export.
- Tests: decision flow, original preservation, diff markers, rewrite thresholds, DOCX export.

### Added — Day 7 (Journal Compliance Agent)
- `manumint.compliance` package: `Requirement`, `ChecklistItem`, `ComplianceReport`,
  guideline ingestion, conservative parser, and checklist evaluation.
- Local `.txt`/`.md`/`.docx` guideline ingestion; no network or journal-name inference.
- Explicit checks for abstract presence/limit/structure, headings, keyword counts,
  American/British spelling variants, numbered vs author-year references, and word limits.
- Unclassified requirement-like statements are retained as `UNKNOWN`/unverifiable rather than
  guessed or auto-applied; every row carries its guideline source.
- `manumint.agents.compliance.ComplianceAgent` and `EditingResult.compliance` attachment.
- `scripts/compliance_check.py`: read-only checklist/report with failure exit status.
- Tests: parser extraction, unknown handling, checklist pass/fail cases, DOCX guideline input.

### Added — Day 6 (Scientific Integrity & Consistency)
- `manumint.integrity` package: `IntegrityIssue`, `IntegrityReport`, `Severity`,
  `IssueCode`, `check_change`, `check_document`, and `IntegrityChecker`.
- Blocking checks for changed numbers, units, statistical expressions, numeric citations,
  and author-year citations.
- Meaning-flag checks for negation, direction/comparison, modality, quantity, causal
  language, and significance language.
- Document checks for abbreviation conflicts, abbreviations used before definition,
  inconsistent term variants, and missing/duplicate/unreferenced figure/table labels.
- `EditingSession` now attaches `integrity`, `rejected`, and `notes` to `EditingResult`
  and blocks unsafe suggestions before offering them.
- Extended `manumint.utils.validate` with unit, statistic, and author-year citation tokens.
- `scripts/integrity_check.py`: read-only document/suggestion integrity report.
- Tests: adversarial numeric/unit/stat/citation cases, meaning flags, consistency fixtures.

### Added — Day 5 (Local AI Integration & Orchestration)
- `manumint.inference.hardware`: local CPU/memory/optional GPU detection, parameter-budget
  recommendation, and installed-model selection.
- `manumint.inference.runtime`: `OllamaRuntime` (loopback-only HTTP) and `CommandRuntime`
  (local executable with prompt on stdin), plus `build_local_runtime`.
- Strict offline guard: rejects remote hosts, credentials, URL arguments, and network helper
  executables; no model download occurs.
- `manumint.agents.local_model.LocalModelAgent`: optional local-model revisions with
  graceful degradation and output cleanup.
- `EditingSession` optionally composes the local model after deterministic agents and records
  enable/skip notes.
- `ModelConfig` gained loopback host, command, and timeout settings; `ManuMintConfig` gained
  explicit `use_local_model` opt-in.
- `scripts/local_check.py`: hardware assessment, model availability, and optional synthetic
  local generation.
- Tests: loopback guard, mocked Ollama/command runtimes, hardware recommendations, local-agent
  behavior, and local-model session integration.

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

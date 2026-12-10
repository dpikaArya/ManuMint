# Day 9 & Day 10 Completion Report — ManuMint

_Date: 2026-12-10_ · _Phases: Day 9 (Reporting, Evaluation & Benchmarking) + Day 10
(Integration, Validation & Release)_ · _Status: COMPLETE_

## Part A — Day 9: Reporting, Evaluation & Benchmarking

### What Was Created
- `src/manumint/reporting/models.py`
  - `REPORT_SCHEMA = "manumint-report/v1"`.
  - `SuggestionRecord`, `DecisionCounts`, `IntegrityCounts`, `ComplianceCounts`,
    `WordMetrics`, and `EditingReport` with JSON serialization and round-trip loading.
  - Suggestion text is redacted by default; SHA-256 hashes and character lengths are always
    recorded so a trail can be verified without storing manuscript prose.
- `src/manumint/reporting/report.py`
  - `build_editing_report`, `format_editing_report`, `document_word_count`,
    `reason_categories`, and `sha256_text`.
  - Combines review decisions, rewrite assessments, integrity outcomes, optional compliance
    results, and before/after word metrics.
- `src/manumint/reporting/audit.py`
  - `AuditError` and `AuditLog`: append-only local JSONL history with schema validation.
- `src/manumint/evaluation/models.py`
  - `BenchmarkCase`, `CaseResult`, and `BenchmarkReport` with accuracy, false positives,
    false negatives, mismatches, mean change ratio, and integrity-preservation metrics.
- `src/manumint/evaluation/datasets.py`
  - `load_cases`, `load_default_cases`, `parse_cases`, and `EvaluationError` with strict
    validation (non-empty fields, unique ids, non-empty dataset).
- `src/manumint/evaluation/data/evaluation_cases.json`
  - 12 synthetic cases across proofreading and academic polishing, including unchanged correct
    sentences and preserved numbers/units/citations.
- `src/manumint/evaluation/benchmark.py`
  - `run_benchmark` runs every case offline and deterministically; exact-match accuracy plus
    integrity checks via `manumint.utils.validate`.
- `scripts/report.py`, `scripts/benchmark.py`, `scripts/audit_history.py`.
- `scripts/review.py` gained `--report`, `--audit`, `--report-text`, and `--audit-text`.

### Tests (Day 9)
- `tests/test_reporting.py` (10): counts, redaction, opt-in text, JSON round-trip, formatting,
  reason categories, compliance counts, audit append/read, missing file, and malformed/unknown
  audit records.
- `tests/test_evaluation.py` (8): default dataset shape, clean benchmark, false-positive and
  false-negative detection, number-loss detection, JSON round-trip, dataset validation, and
  missing-file handling.

## Part B — Day 10: Integration, Validation & Release

### What Was Created
- `tests/test_e2e.py` (1): DOCX ingestion → suggestion → accept-all → accepted-only export →
  re-ingestion, plus report/audit generation and the benchmark; asserts the source DOCX hash is
  unchanged and numbers/units survive.
- Configuration cleanup:
  - Removed the unused `PrivacyConfig.require_local_runtime`; `allow_network` remains the
    enforced contract.
  - Deduplicated repeated `kJ`/`kg` tokens in `manumint.utils.validate`.
  - `requirements.txt` and `requirements-dev.txt` now defer to `pyproject.toml`.
- `pyproject.toml` includes the evaluation dataset as package data.
- Updated `README.md`, `docs/ARCHITECTURE.md`, `CHANGELOG.md`, and `PROJECT_STATUS.md`.

### Day 9–10 Manual Validation
- `python scripts/benchmark.py --strict`:
  `12/12 passed`, `0` false positives, `0` false negatives, `12/12` integrity preserved.
- `python scripts/report.py` writes a redacted JSON report; `--include-text` keeps suggestion
  text; `--audit` appends a JSONL entry.
- `python scripts/audit_history.py` renders stored entries and rejects invalid JSON/schema.
- `scripts/review.py --accept-all --output ... --report ... --audit ...` writes the reviewed
  DOCX, report, and audit entry in one pass.

---

## Overall Test Results
Tooling: local venv, editable install, `pytest`, `ruff`.

```
198 passed in ~7s
ruff check src tests scripts -> All checks passed.

backup 4 · cli 3 · compare 3 · compliance 23 · config 7 · docx_ingest 8
docx_roundtrip 10 · e2e 1 · evaluation 8 · guards 2 · hardware 5 · integrity 17
local_model 11 · models 3 · polishing 9 · proofreading 28 · reporting 10
review 14 · runtime 17 · session 9 · validate 6
```

## What Remains Incomplete
The 10-day roadmap is complete. Remaining work is optional: broader grammar/style coverage,
local-model benchmarking on user-installed models, and external validation on anonymized
corpora.

## Estimated Free-Model Capacity Used
- Usage quotas are not exposed by the CLI; 0 provider credentials configured.
- Day 9/10 implementation used local commands, local Python libraries, and local tests only.
- No paid service, remote inference, or journal website access was used.
- Repository fixtures and benchmark cases are synthetic and non-confidential.

## Release
- Version: `0.1.0` (see `pyproject.toml` and `docs/RELEASE_v0.1.0.md`).
- Tag: `v0.1.0`.

---

## Addendum - Local Web Interface

Status: COMPLETE.

### Delivered
- Five-section Streamlit interface: New Manuscript, Manuscript Editor, Journal Guidelines,
  Quality Assessment, and Reports & History.
- UI-agnostic service layer for private uploads, analysis, decisions, accepted-only export,
  reports, history, guideline previews, benchmark, storage inspection, and deletion.
- Local-only workspace under `data/runtime/ui_workspace/`; originals are never overwritten.
- Localhost Streamlit configuration with usage statistics disabled.
- `AppTest` smoke tests plus service tests; benchmark remains 12/12.

### Verification
- `pytest`: 214 passed.
- `ruff check src tests scripts app.py`: all checks passed.
- Local server smoke check: `http://localhost:8501` returned HTTP 200.

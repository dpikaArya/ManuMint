# ManuMint v0.1.0 — Release Notes

_Released: 2026-12-10_

ManuMint is a fully local, free, agentic system for scientific manuscript language
improvement. This first release covers the complete deterministic pipeline and the optional
loopback-only local-model integration.

## Highlights
- **DOCX in / DOCX out** with structure-preserving ingestion, verified backups, and a source
  that is never modified.
- **Three modes:** proofreading, academic polishing, and journal-specific terminology.
- **Integrity guard:** blocks changes to numbers, units, statistics, and citations; flags
  meaning-sensitive changes; checks abbreviations and figure/table references.
- **Guideline compliance:** local `.txt`/`.md`/`.docx` guideline ingestion with traceable
  checklists; unknown requirements stay unverifiable rather than guessed.
- **Author review:** word-level diffs, immutable accept/reject decisions, minimal-intervention
  flags, and accepted-only export.
- **Reporting & audit:** JSON reports (redacted by default) and an append-only local JSONL
  history.
- **Evaluation:** a synthetic 12-case benchmark with accuracy, false-positive/negative, change
  ratio, and integrity-preservation metrics.
- **Optional local model:** loopback-only Ollama or a local command runtime; no downloads and no
  remote endpoints.

## Install
Requires Python 3.11+ (tested on 3.14) and Git.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e .[dev]
```

## Verify
```powershell
python -m pytest -q
python -m ruff check src tests scripts
python scripts/benchmark.py --strict
```

Expected: 198 tests pass, lint is clean, and the benchmark reports 12/12 passing with 12/12
integrity preservation.

## Quick start
```powershell
python scripts/review.py manuscript.docx --mode academic_polishing --accept-all `
    --output manuscript_reviewed.docx `
    --report manuscript_report.json --audit .manumint/audit.jsonl
python scripts/audit_history.py .manumint/audit.jsonl --last 5
```

## Privacy
- No manuscript content leaves the machine.
- No API keys, paid services, telemetry, or remote inference.
- Model downloads are a separate, explicit user action.

## Known limitations
- Deterministic proofreading/polishing are high-precision rule engines, not full grammar models.
- Local-model quality and speed depend on the installed model and hardware.
- Meaning checks are conservative heuristics that highlight likely changes for review.
- Compliance parsing is deliberately conservative and statement-based.
- A paragraph edit keeps formatting from its first run (mixed inline formatting can collapse);
  unchanged blocks pass through untouched.

## Full roadmap
All ten phases are complete. See `PROJECT_STATUS.md`, `CHANGELOG.md`, and
`DAY_COMPLETION_REPORT.md` for details.

## Post-release addendum: local web interface

A local Streamlit interface now ships alongside the v0.1.0 pipeline:

- Five sections: New Manuscript, Manuscript Editor, Journal Guidelines, Quality Assessment,
  Reports & History.
- Browser access at `http://localhost:8501` via `python scripts/run_ui.py`.
- UI-agnostic service layer, localhost-only server, telemetry disabled.
- App-managed workspace for uploads, guidelines, exports, reports, and history, with deletion
  controls.
- Verified with 214 passing tests, clean lint, and a local HTTP 200 smoke check.

<div align="center">

# ManuMint

**Local, agentic manuscript language improvement with minimal intervention.**

Proofread, polish, and check a scientific manuscript against your journal's own guidelines —
without sending a word of it off your computer.

[Quick start](#quick-start) · [Features](#what-the-app-does) · [Privacy](#privacy-and-local-data) · [Architecture](#architecture) · [Testing](#testing) · [Docs](#documentation)

</div>

## Why ManuMint

Scientific authors need language help that does not rewrite their science. ManuMint proposes
small, reviewable edits, preserves numbers, units, statistics, citations, and meaning, and
lets the author accept or reject every change before export. The interface is a local web app:
no account, no API key, no cloud upload, and no manuscript content leaving the machine.

## What the app does

ManuMint opens in the browser at `http://localhost:8501` with five sections:

| Section | What it is for |
|---|---|
| **New Manuscript** | Upload a `.docx`, choose proofreading, academic polishing, or journal compliance, and run the local analysis. |
| **Manuscript Editor** | Review suggestions side by side against the original, accept or reject each one, and export only accepted edits. |
| **Journal Guidelines** | Upload `.txt`, `.md`, or `.docx` author guidelines and optional `source=target` terminology pairs. |
| **Quality Assessment** | Inspect integrity findings, change metrics, guideline outcomes, and run the offline 12-case benchmark. |
| **Reports & History** | Download editing reports and reviewed DOCX files, inspect local storage, and delete individual entries or all app data. |

### Editing modes

1. **Proofreading** — grammar, spelling, punctuation, articles, prepositions, tense, and
   subject–verb agreement.
2. **Academic polishing** — the proofreading pass plus conservative clarity and concision edits.
3. **Journal compliance** — the language passes plus a checklist derived only from the
   guideline file you upload and any terminology pairs you provide.

### Review and export guarantees

- Every change is a suggestion; nothing is applied silently.
- The original DOCX is never modified or overwritten.
- Only accepted suggestions are written to the exported DOCX.
- Numbers, units, statistics, and citations are checked before a suggestion is offered.
- Broad rewrites receive minimal-intervention warnings.
- Reports are local JSON; history is a local, inspectable workspace you can delete.

## Quick start

Requirements: **Python 3.11+** (tested with Python 3.14 on Windows), Git, and a browser.

```powershell
git clone https://github.com/dpikaArya/ManuMint.git
cd ManuMint
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Start the local web app:

```powershell
python scripts/run_ui.py
```

Then open **http://localhost:8501**. Equivalently:

```powershell
streamlit run app.py
```

The server binds to `localhost` only. Streamlit usage statistics are disabled in
`.streamlit/config.toml`; the app itself makes no network calls for manuscript content.

`requirements.txt` and `requirements-dev.txt` are thin wrappers around `pyproject.toml`, so
`pip install -r requirements-dev.txt` also works.

## Typical workflow

1. Open **New Manuscript**, upload the DOCX, pick a mode, and click **Analyze manuscript**.
2. Open **Manuscript Editor** and accept or reject each suggestion. The left panel always shows
   the original wording.
3. Optionally open **Journal Guidelines** to attach the journal's guidelines and terminology,
   then re-run the analysis.
4. Check **Quality Assessment** for integrity findings and local benchmark results.
5. Export the reviewed DOCX, then find the file and its report under **Reports & History**.

## Journal guidelines and terminology

- Guidelines are read locally from `.txt`, `.md`, or `.docx`.
- ManuMint extracts only rules explicitly written in the file; it does not invent requirements
  from a journal name.
- Recognized checks include abstract limits, headings, keywords, spelling variants, reference
  style, and word limits. Unrecognized rules remain visible for manual review.
- Terminology pairs are optional and use one `SOURCE=TARGET` mapping per line (for example
  `color=colour`). They apply only to Journal compliance mode.

## Privacy and local data

ManuMint is designed for unpublished manuscripts:

- **Local-only processing.** No manuscript or guideline text is sent to a cloud service,
  external API, or paid model.
- **No API keys.** The app runs with the bundled deterministic agents; local models are optional.
- **Originals are untouched.** Uploads are copied into an app-managed workspace; source files
  are never overwritten.
- **Transparent storage.** The default workspace is `data/runtime/ui_workspace/` with
  `uploads/`, `guidelines/`, `outputs/`, and `history/`.
- **Deletion is explicit.** Remove one history entry or use **Delete all local UI data** in
  **Reports & History**. Files outside that workspace are not touched.
- **Telemetry off.** `.streamlit/config.toml` disables Streamlit usage statistics.

The repository contains synthetic, non-confidential fixtures only.

## Command-line helpers

The local web app is the main interface, but every stage remains scriptable:

```powershell
python scripts/review.py manuscript.docx --mode academic_polishing --interactive
python scripts/review.py manuscript.docx --mode proofreading --accept-all `
    --output manuscript_reviewed.docx `
    --report manuscript_report.json --audit .manumint/audit.jsonl
python scripts/compliance_check.py manuscript.docx guidelines.txt
python scripts/integrity_check.py manuscript.docx
python scripts/benchmark.py --strict
python scripts/report.py manuscript.docx --output manuscript_report.json
python scripts/audit_history.py .manumint/audit.jsonl --last 5
```

## Architecture

```text
Streamlit pages (manumint.ui.streamlit_app)
        │  rendering only
        ▼
UI service (manumint.ui.service)
        │  uploads, review state, export, reports, history
        ▼
Backend pipeline (core, agents, integrity, compliance, review, reporting, evaluation, io)
```

The UI layer is deliberately thin and independently testable:

- `manumint.ui.service` contains no Streamlit imports and is tested directly.
- `manumint.ui.streamlit_app` renders data and calls the service; it owns no manuscript logic.
- `.streamlit` configuration and `app.py` are local launch concerns only.
- The backend never depends on the UI package.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full layer and invariant model.

## Project layout

```text
ManuMint/
  app.py                      # Streamlit launcher
  .streamlit/config.toml      # local-only server, telemetry disabled
  docs/                       # architecture, roadmap, release notes, standards
  src/manumint/
    ui/                       # Streamlit app + UI-agnostic service
    core/                     # config, models, orchestration
    agents/                   # proofreading, polishing, journal, compliance, local model
    inference/                # hardware assessment + loopback-only local runtimes
    integrity/                # numeric/unit/stat/citation and consistency guards
    compliance/               # guideline ingestion + traceable checklists
    review/                   # diffs, decisions, rewrite flags, accepted export
    reporting/                # editing reports + append-only local audit history
    evaluation/               # synthetic benchmark dataset + metrics
    io/                       # DOCX ingestion, preservation, export
    utils/                    # shared helpers
  tests/                      # unit, integration, UI service, and AppTest coverage
  scripts/                    # local CLI helpers and UI launcher
  data/samples/               # synthetic/non-confidential fixtures only
```

## Testing

```powershell
python -m pytest -q
python -m ruff check src tests scripts app.py
```

Current status:

- **214 tests passing** (198 backend + 16 UI service/AppTest).
- `ruff` clean.
- Offline benchmark: **12/12 cases passing**, 12/12 integrity preservation, 0 false
  positives, 0 false negatives.
- UI smoke tests start the app, visit all five sections, verify the privacy statement, and run
  the benchmark through `streamlit.testing.v1.AppTest`.

Automated tests use synthetic fixtures and mocked local runtimes; they never contact the
network.

## Project status

The deterministic local pipeline and the local web interface are complete for `v0.1.0`.

| Phase | Delivered |
|---|---|
| Days 1–2 | Package, config, models, CLI, DOCX ingestion/preservation, verified backups |
| Days 3–4 | Proofreading, academic polishing, three editing modes |
| Day 5 | Local runtime assessment and loopback-only optional model integration |
| Day 6 | Integrity and consistency guards |
| Day 7 | Journal guideline ingestion and compliance checklists |
| Day 8 | Author review, immutable decisions, accepted-only export |
| Days 9–10 | Reports, audit history, benchmark, end-to-end tests, v0.1.0 release |
| UI phase | Five-section Streamlit app, UI service layer, AppTest coverage, local-only storage |

Known limitations are listed in [`PROJECT_STATUS.md`](PROJECT_STATUS.md). They include the
high-precision rule-based language agents, conservative meaning checks, and mixed inline
formatting collapse in edited paragraphs.

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — layers, invariants, data flow
- [`docs/CODING_STANDARDS.md`](docs/CODING_STANDARDS.md) — engineering conventions
- [`docs/ROADMAP_10_DAY.md`](docs/ROADMAP_10_DAY.md) — ten-day delivery plan
- [`docs/RELEASE_v0.1.0.md`](docs/RELEASE_v0.1.0.md) — release notes
- [`PROJECT_STATUS.md`](PROJECT_STATUS.md) — current status and limitations
- [`CHANGELOG.md`](CHANGELOG.md) — change history
- [`DAY_COMPLETION_REPORT.md`](DAY_COMPLETION_REPORT.md) — delivery checkpoints

## License

Apache License 2.0 — see [`LICENSE`](LICENSE). Free and open source; no proprietary
dependencies are required for the local workflow.

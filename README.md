# ManuMint

**ManuMint** is a fully local, free, agentic AI system for scientific manuscript language improvement.

## Mission
Improve scientific English while preserving the author's original voice, structure, and scientific meaning. Manuscript content is processed locally and is never uploaded to external servers by the application.

## Core Principles (Non-Negotiable)
- **Local-only processing:** No manuscript text, datasets, or unpublished results are sent to external services.
- **Free & open-source only:** No paid APIs, paid models, subscriptions, or services.
- **No API keys required:** The application must run without any API key.
- **Minimal intervention:** Preserve author voice, sentence/paragraph structure where possible; do not rewrite correct sentences.
- **Scientific integrity:** Never change numbers, statistics, units, citations, references, terminology, or scientific meaning.
- **Reviewable changes:** Substantial edits must be traceable, reviewable, and reversible.
- **No fabricated content:** No new claims, findings, interpretations, or references.

## Planned Editing Modes
1. **Proofreading** — grammar, spelling, punctuation, mechanics.
2. **Academic polishing** — clarity/readability with minimal, reviewable suggestions.
3. **Journal-specific language editing** — language/format checks against user-provided journal guidelines (no invented requirements).

## Project Status
See `PROJECT_STATUS.md` and `docs/ROADMAP_10_DAY.md`. Current phase: **Day 1 (Foundation & Architecture)**.

## Repository Layout
```
ManuMint/
  docs/                 # Architecture, roadmap, standards, assessments
  src/manumint/         # Application source
    core/               # Config, models, pipeline/orchestration
    agents/             # Editing/review agents (minimal, integrity, compliance, etc.)
    io/                 # DOCX ingestion/reconstruction/export
    ui/                 # Local review interface (later phase)
    utils/              # Shared utilities (logging, diff, validation)
  tests/                # Unit/integration/regression tests
  scripts/              # Local helper scripts
  data/samples/         # Synthetic/non-confidential test fixtures only
```

## Development Setup (Local, Free)
Requirements: Python 3.11+ (tested with Python 3.14 in dev environment), Git.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

Run tests:
```powershell
python -m pytest -q
```

## Offline / Privacy Guarantee (Application Design)
- The application uses local libraries and local model runtimes only.
- No network calls are made for manuscript processing.
- Model downloads (if any, in later phases) are a separate, explicit user action; default workflow assumes models are already available locally.
- Sample/test data in this repo must be synthetic or non-confidential.

## License
TBD (to be set to a permissive open-source license with project owner confirmation). No proprietary dependencies.

## Development Workflow
Work is delivered in 10 daily phases with tests and checkpoints. See `docs/ROADMAP_10_DAY.md` and `DAY_COMPLETION_REPORT.md`.

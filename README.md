# ManuMint

**ManuMint** is a fully local, agentic AI system for scientific manuscript language improvement.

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
See `PROJECT_STATUS.md` and `docs/ROADMAP_10_DAY.md`. Current phase: **Days 1–10 complete
(v0.1.0)** — local pipeline, review workflow, compliance/integrity checks, reporting,
benchmarking, and end-to-end tests.

## Repository Layout
```
ManuMint/
  docs/                 # Architecture, roadmap, standards, assessments
  src/manumint/         # Application source
    core/               # Config, models, pipeline/orchestration
    agents/             # Editing/review agents (minimal, integrity, compliance, etc.)
    inference/          # Hardware assessment + loopback-only local runtimes
    integrity/          # Numeric/unit/stat/citation guards + consistency checks
    compliance/         # Guideline ingestion + traceable compliance checklists
    review/             # Diff review, decisions, rewrite flags, accepted export
    reporting/          # Editing reports + append-only local audit history
    evaluation/         # Synthetic benchmark dataset + regression metrics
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
pip install -e .[dev]
```

`requirements.txt` and `requirements-dev.txt` are thin wrappers around `pyproject.toml` for
environments that expect them (`pip install -r requirements-dev.txt` also works).

Run tests:
```powershell
python -m pytest -q
```

## DOCX Ingestion & Preservation (Day 2)
ManuMint reads DOCX files locally and preserves the source document.

```python
from manumint.io import DocxManuscript, create_backup, ingest_docx

record = create_backup("manuscript.docx")   # verified, timestamped copy
manuscript = DocxManuscript("manuscript.docx")
for block in manuscript.document.blocks:
    print(block.index, block.kind, block.style_name, block.text[:60])

manuscript.export("manuscript_roundtrip.docx")   # read-only source, preserved formatting
```

Command-line helper:
```powershell
python scripts/docx_tool.py inspect manuscript.docx
python scripts/docx_tool.py roundtrip manuscript.docx manuscript_roundtrip.docx
```

Guarantees:
- Extraction covers headings, paragraphs, captions, tables, and reference sections in body order.
- The source file is never modified or overwritten.
- Round-trip export rebuilds from a fresh copy, preserving paragraph styles, table structure, and run formatting.
- Backups are hash-verified and stored under `manumint_backups/` by default.

## Proofreading & Academic Polishing (Days 3–4)
Two local, deterministic agents emit **reviewable suggestions** (never silent rewrites):

- **Proofreading** — spelling, punctuation spacing, articles (a/an), preposition errors,
  tense errors, plural subject-verb agreement, and paragraph-start capitalization.
- **Academic polishing** — conservative clarity/concision edits such as `in order to` → `to`,
  `prior to` → `before`, and `utilize` → `use`.

Three editing modes:

1. `proofreading` — proofreading agent only.
2. `academic_polishing` — proofreading + polishing.
3. `journal_specific` — proofreading + polishing + user-supplied preferred terminology.
   Journal requirements are never invented; a `JournalProfile` must be provided explicitly.

```python
from manumint.agents import JournalProfile
from manumint.core.config import EditingMode, ManuMintConfig
from manumint.core.session import EditingSession
from manumint.utils import format_before_after

document = ...  # from manumint.io.ingest_docx("manuscript.docx")
config = ManuMintConfig(editing_mode=EditingMode.ACADEMIC_POLISHING)
result = EditingSession(config).propose(document)

for suggestion in result.suggestions:
    print(format_before_after(suggestion.original, suggestion.proposed))
```

Command-line helper (read-only, prints suggestions):
```powershell
python scripts/proofread.py manuscript.docx --mode proofreading
python scripts/proofread.py manuscript.docx --mode academic_polishing
python scripts/proofread.py manuscript.docx --mode journal_specific --journal-term trend=pattern
```

Guarantees:
- Processing is fully local; no LanguageTool download, network call, or paid service is used.
- Tables, reference lists, and headings are left untouched.
- Suggestions that would change numbers, units, statistics, or citations are rejected.
- Correct sentences are returned unchanged (no suggestion is emitted).

## Local AI Integration & Orchestration (Day 5)
ManuMint can optionally use a model that is already installed on the machine. No model is
downloaded, and no remote endpoint is accepted.

- **Hardware assessment:** CPU count, system memory, and optional `nvidia-smi` detection.
- **Model guidance:** conservative parameter budget and installed-model recommendation.
- **Ollama adapter:** loopback-only (`127.0.0.1` / `localhost` / `::1`); rejects remote hosts,
  credentials, paths, and non-HTTP endpoints.
- **Command adapter:** runs a local executable (for example a llama.cpp CLI) with the prompt on
  stdin; rejects network helper executables and URL arguments.
- **Graceful degradation:** when no runtime/model is configured or available, the deterministic
  proofreading/polishing agents still run and the session records a skip note.

```python
from manumint.core.config import EditingMode, ManuMintConfig, ModelConfig
from manumint.core.session import EditingSession

config = ManuMintConfig(
    editing_mode=EditingMode.ACADEMIC_POLISHING,
    use_local_model=True,
    model=ModelConfig(runtime="ollama", model_name="llama3.2:latest"),
)
result = EditingSession(config).propose(document)
print(result.agents)   # e.g. ('proofreading', 'polishing', 'local_model')
print(result.notes)
```

Local inspection helper:
```powershell
python scripts/local_check.py
python scripts/local_check.py --runtime ollama --model llama3.2:latest
python scripts/local_check.py --runtime ollama --model llama3.2:latest `
    --generate "The results shows a clear trend in 42 samples."
```

## Scientific Integrity & Consistency (Day 6)
Every proposed edit passes integrity checks before it becomes a suggestion:

- **Blocking (error):** numbers, units, statistical expressions, numeric citations, and
  author-year citations must be unchanged. Violations are rejected and recorded in
  `EditingResult.rejected`.
- **Flags (warning):** negation changes, direction/comparison flips, modality changes,
  quantity changes, causal language changes, and significance language changes.
- **Document checks:** abbreviation conflicts, abbreviations used before definition,
  inconsistent term variants, missing/duplicate/unreferenced figure and table labels.

```python
from manumint.integrity import check_document

report = check_document(document)
for issue in report.issues:
    print(issue.severity, issue.code, issue.message)
print("blocking:", report.blocking)
```

Command-line helper:
```powershell
python scripts/integrity_check.py manuscript.docx
python scripts/integrity_check.py manuscript.docx --mode academic_polishing
```

Integrity errors do not silently rewrite anything: they block unsafe suggestions and remain
visible for review. Document-level findings are attached to `EditingResult.integrity`.

## Journal Compliance (Day 7)
ManuMint can read local journal guidelines (`.txt`, `.md`, or `.docx`) and build a checklist
strictly from explicitly stated requirements. It never infers rules from the journal name or
general domain knowledge.

- Recognized checks: abstract presence/word limit/structure, required headings, keyword counts,
  American/British spelling variants, numbered vs author-year reference format, and total word
  limits.
- Unrecognized requirement-like statements are retained as `UNKNOWN`/unverifiable for manual
  review instead of being guessed or auto-applied.
- Every checklist row includes its source line from the supplied guideline.

```powershell
python scripts/compliance_check.py manuscript.docx guidelines.txt
python scripts/compliance_check.py manuscript.docx guidelines.docx
```

```python
from manumint.agents.compliance import ComplianceAgent
from manumint.compliance import format_report

agent = ComplianceAgent.from_guideline_file("guidelines.txt")
report = agent.check(document)
print(format_report(report))
```

Attach a checklist to an editing session:
```python
result = EditingSession(config, compliance_agent=agent).propose(document)
print(result.compliance.failures if result.compliance else "no checklist")
```

## Author Review & Accepted Export (Day 8)
Suggestions are reviewed with a word-level diff. Accept/reject decisions are explicit, and an
accepted export is built from a fresh copy of the source; the original DOCX is never modified.

- Immutable `ReviewSession` decisions (`accept`, `reject`, `accept_all`, `reject_all`).
- Minimal-intervention flags for broad rewrites, added/removed content, and sentence-structure
  changes.
- `accepted_document()` applies only accepted suggestions and rejects stale/conflicting edits.
- `export_accepted()` writes a new DOCX through the existing preservation-aware exporter.

```powershell
python scripts/review.py manuscript.docx --mode academic_polishing
python scripts/review.py manuscript.docx --mode proofreading --accept-all `
    --output manuscript_reviewed.docx
python scripts/review.py manuscript.docx --guidelines guidelines.txt --interactive `
    --output manuscript_reviewed.docx
```

```python
from manumint.review import ReviewSession, export_accepted

session = ReviewSession(document, result.suggestions).accept(0).reject(1)
print(session.render_all())
export_accepted(session, manuscript, "manuscript_reviewed.docx")
```

## Reporting, Evaluation & Audit History (Day 9)
Every pass can produce a local, serializable report and an append-only audit entry.

- **Editing report:** accepted/rejected/pending counts, reason categories, minimal-intervention
  change ratios, integrity outcomes, optional compliance outcomes, and before/after word metrics.
- **Privacy-preserving:** suggestion text is redacted by default; SHA-256 hashes and character
  lengths are always recorded. Use `--include-text` (or `include_text=True`) to keep text.
- **Audit history:** JSON Lines appended to a local file, one report per line.
- **Benchmark:** a synthetic 12-case dataset measures exact-match accuracy, false positives,
  false negatives, mismatches, mean change ratio, and number/unit/stat/citation preservation.

```powershell
python scripts/report.py manuscript.docx --output manuscript_report.json
python scripts/report.py manuscript.docx --accept-all --audit .manumint/audit.jsonl
python scripts/benchmark.py
python scripts/benchmark.py --strict --json-output benchmark.json
python scripts/audit_history.py .manumint/audit.jsonl --last 5
```

`scripts/review.py` can write both artifacts in the same pass:

```powershell
python scripts/review.py manuscript.docx --mode academic_polishing --accept-all `
    --output manuscript_reviewed.docx `
    --report manuscript_report.json --audit .manumint/audit.jsonl
```

```python
from manumint.evaluation import run_benchmark
from manumint.reporting import AuditLog, build_editing_report

report = build_editing_report(session, document, result)
AuditLog(".manumint/audit.jsonl").append(report)

benchmark = run_benchmark()
assert benchmark.failed == 0 and benchmark.all_preserved
```

## Integration & Release (Day 10)
- End-to-end coverage: DOCX in → review decisions → accepted-only export → re-ingestion.
- The source DOCX hash is verified unchanged; accepted edits and units/numbers survive.
- Full suite: **198 tests** passing, `ruff` clean; all automated runs are offline.
- Version `0.1.0`; see `docs/RELEASE_v0.1.0.md`.

## Offline / Privacy Guarantee (Application Design)
- The application uses local libraries and local model runtimes only.
- No outbound network calls are made for manuscript processing.
- Local inference uses loopback only; remote hosts, credentials, and network helper
  executables are rejected by the runtime guard.
- Model downloads (if any) are a separate, explicit user action; ManuMint never downloads a
  model during manuscript processing.
- Sample/test data in this repo must be synthetic or non-confidential.

## License
Apache License 2.0 — see `LICENSE`. Permissive open-source; no proprietary dependencies.

## Development Workflow
Work is delivered in 10 daily phases with tests and checkpoints. See `docs/ROADMAP_10_DAY.md` and `DAY_COMPLETION_REPORT.md`.

# Architecture — ManuMint

## Goals
A modular, local-only, free/open-source agentic pipeline that improves scientific manuscript language with **minimal intervention** while guaranteeing scientific integrity and author voice.

## High-Level Flow
```
Browser (localhost:8501) -> [Streamlit pages: 5 sections] -> [UI service]
     -> local workspace (uploads, guidelines, outputs, history)
DOCX -> [Ingestion & Preservation] -> Document Model (structured)
     -> [Session Orchestrator]
          -> Proofreading Agent
          -> Academic Polishing Agent
          -> Optional Local Model Agent (loopback-only)
          -> User-supplied Journal Language Agent
          -> Integrity & Consistency Checks (per suggestion + document)
          -> Optional Guideline Parser -> Compliance Agent (checklist only)
     -> Suggestion Set (with provenance + diffs + integrity + compliance report)
     -> [Review & Apply Gate]  (diff, accept/reject, minimal-intervention validation)
     -> [Reconstruction & Export] -> DOCX (original preserved, backup kept)
     -> [Reporting & Audit Log]
```

## Layers
0. **UI Layer (`manumint.ui`)**
   - `streamlit_app`: five local screens (New Manuscript, Manuscript Editor, Journal Guidelines,
     Quality Assessment, Reports & History); rendering and navigation only.
   - `service`: UI-agnostic adapter for upload storage, analysis, decisions, accepted export,
     reports, history, guideline previews, benchmark, and deletion. No Streamlit imports.
   - `formatting`: escaped, presentation-safe diff/HTML helpers.
   - The backend never imports the UI package; the UI owns no manuscript-processing logic.
   - `app.py` launches the app; `.streamlit/config.toml` binds to localhost and disables usage
     statistics.

1. **IO Layer (`manumint.io`)**
   - DOCX ingestion, structured document model, backup, reconstruction/export.
   - Reads the body in order (paragraphs + tables); classifies headings, captions, and references.
   - Backups are hash-verified. Export rebuilds from a fresh source copy and applies only changed
     block text, preserving styles/formatting and refusing to overwrite the source.
   - Must preserve structure/formatting; round-trip fidelity is a hard requirement.

2. **Core Layer (`manumint.core`)**
   - `config`: settings (editing mode, local model config, privacy guard flags).
   - `models`: dataclasses for Document, Paragraph, Suggestion, ReviewDecision, etc.
   - `session`: mode-based composition of local text agents; returns reviewable suggestions
     without mutating the source document. Per-suggestion integrity gates and document-level
     consistency checks are attached to `EditingResult`.

3. **Inference Layer (`manumint.inference`)**
   - `hardware`: local CPU/memory/GPU assessment and parameter-budget recommendations.
   - `runtime`: `OllamaRuntime` (loopback-only HTTP) and `CommandRuntime` (local executable,
     prompt on stdin) with a strict offline guard; graceful unavailability.
   - No model downloads and no remote endpoints.

4. **Agents Layer (`manumint.agents`)**
   - `base`: shared text-agent contract and numeric-preservation guard.
   - `proofreading`: deterministic spelling, punctuation, article, preposition, tense,
     agreement, and capitalization rules (implemented, Day 3).
   - `polishing`: conservative clarity/concision suggestions (implemented, Day 4).
   - `journal`: user-supplied preferred terminology only; no invented requirements
     (implemented, Day 4).
   - `local_model`: optional local generation agent with graceful degradation (Day 5).
   - `compliance`: guideline-derived checklist only; never rewrites or invents rules (Day 7).
   - Agents emit **suggestions** or read-only reports, not silent mutations.

5. **Integrity Layer (`manumint.integrity`)**
   - Blocks suggestions that change numbers, units, statistics, or citations.
   - Flags negation/direction/modality/quantity/causal/significance changes.
   - Checks abbreviation and terminology consistency; figure/table label references.
   - Implemented in Day 6; review/export consumes its blocking report.

6. **Compliance Layer (`manumint.compliance`)**
   - Reads local `.txt`/`.md`/`.docx` guidelines; extracts only explicit requirements.
   - Generates traceable checklists for abstract, headings, keywords, spelling, references,
     and word limits; unclassified requirements remain `UNKNOWN`/unverifiable.
   - No requirement is inferred from the journal name or general domain knowledge.

7. **Review Layer (`manumint.review`)**
   - Word-level diff highlighting; per-suggestion accept/reject decisions.
   - Immutable decisions and a fresh accepted document; the source is never mutated.
   - Minimal-intervention validator flags broad rewrites, added/removed content, and
     sentence-structure changes. `scripts/review.py` exports accepted edits.

8. **Reporting Layer (`manumint.reporting`)**
   - `EditingReport` summarizes decisions, reason categories, rewrite ratios, integrity and
     optional compliance outcomes, and before/after word metrics.
   - Privacy-preserving: suggestion text is redacted by default; SHA-256 hashes and lengths
     are always stored. Text is kept only on explicit opt-in.
   - `AuditLog` appends reports to a local, schema-checked JSONL history.

9. **Evaluation Layer (`manumint.evaluation`)**
   - Synthetic benchmark dataset shipped as package data; strict loader validation.
   - `run_benchmark` measures exact-match accuracy, false positives/negatives, mismatches,
     change ratio, and number/unit/statistic/citation preservation.
   - Fully offline and deterministic; used as a regression gate (`--strict`).

10. **Utils (`manumint.utils`)**
    - Logging, text diffing, validation helpers, safe path handling.

## Agent Responsibilities
| Agent | Input | Output | Must NOT |
|------|-------|--------|----------|
| Proofreading | paragraph text | grammar/mechanics suggestions | rewrite correct sentences |
| Polishing | paragraph text | clarity/concision suggestions | change meaning/tone/voice; add claims |
| Local model | paragraph text + local runtime | reviewable revision or skip | use remote/paid services; invent claims |
| Journal language | text + user terms | terminology suggestions | invent requirements |
| Compliance | document + supplied guidelines | traceable checklist | invent/assume journal rules; rewrite text |
| Integrity | original + proposed + document | pass/flag/block decisions | allow numeric/unit/stat/citation changes |
| Review session | suggestions + decisions | accepted document + rewrite flags | mutate the source; apply rejected edits |
| Reporting | session + result | serializable report + audit entry | store manuscript text by default; leak content |
| Evaluation | synthetic cases | accuracy + preservation metrics | require network; use confidential data |
| UI service | uploads + author actions | local files, review state, reports, history | process manuscripts; import Streamlit; overwrite originals |
| Streamlit pages | service data + decisions | rendered screens and widgets | own manuscript logic; call external services |
| Orchestrator | document + config | ordered suggestion set + reports | bypass integrity gate |

## Data Flow & Invariants
- **Invariant 1:** Original document bytes are backed up before any edit.
- **Invariant 2:** Every accepted change is traceable to a suggestion + decision.
- **Invariant 3:** Integrity gate runs on every suggestion and on the document; blocking
  violations prevent unsafe suggestions from being offered.
- **Invariant 4:** No outbound network access for manuscript content; local inference is
  loopback-only and rejects remote hosts, credentials, and network helpers.
- **Invariant 5:** Compliance checklist rows trace back to explicit user-supplied guideline
  statements; unparseable requirements are surfaced, never invented or auto-applied.
- **Invariant 6:** Review decisions are explicit; only accepted suggestions enter the fresh
  accepted document, and the original source remains byte-for-byte untouched.
- **Invariant 7:** Reconstruction preserves structure; unmatched/unsafe edits are rejected.
- **Invariant 8:** Reports are valid JSON (`manumint-report/v1`); audit entries are append-only
  and schema-checked. Suggestion text is redacted unless the caller opts in.
- **Invariant 9:** Benchmark cases are synthetic; metrics are computed locally and never call
  the network.
- **Invariant 10:** The web UI stores uploads, guidelines, outputs, reports, and history only
  under its app-managed workspace; deletion removes only those files and never original uploads.
- **Invariant 11:** The Streamlit layer depends on `manumint.ui.service`, never the reverse;
  import of `manumint.ui` does not import Streamlit. The server binds to localhost and usage
  statistics are disabled.

## Offline & Privacy Design
- The web interface is a local Streamlit server on `localhost`; usage statistics are disabled.
- Local libraries and local model runtimes only (Ollama or llama.cpp-style commands).
- Hardware assessment and model selection are local and never trigger a download.
- Model downloads remain explicit, separate, user-initiated actions.
- The runtime guard enforces loopback endpoints and rejects network helper executables.
- Interface storage is transparent (`data/runtime/ui_workspace/`) and deletable from the app.

## Test Strategy
- **Unit tests:** config/models/agents/IO helpers/inference guards/integrity/compliance/review/
  reporting/evaluation/UI service.
- **UI tests:** `streamlit.testing.v1.AppTest` starts the app, visits all five sections, checks
  the privacy statement, and runs the benchmark; service tests cover upload, review, export,
  history, guideline previews, deletion, and storage without importing Streamlit.
- **Integration tests:** pipeline ordering, local-model degradation, integrity gating,
  guideline checklist attachment, accept/reject export, report/audit writing.
- **Mocked local inference:** fake runtimes keep the suite fully offline.
- **Regression fixtures:** synthetic manuscripts, guidelines, benchmark cases, and expected
  suggestions/metrics.
- **E2E:** synthetic DOCX → review → accepted export → re-ingestion, plus report/audit and a
  benchmark regression gate.

## Non-Goals (for now)
- Cloud services, paid models, telemetry, or automatic paid fallbacks.
- Heavy agent frameworks; orchestration stays lightweight and explicit.

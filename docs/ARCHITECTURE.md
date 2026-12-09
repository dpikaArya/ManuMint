# Architecture — ManuMint

## Goals
A modular, local-only, free/open-source agentic pipeline that improves scientific manuscript language with **minimal intervention** while guaranteeing scientific integrity and author voice.

## High-Level Flow
```
DOCX -> [Ingestion & Preservation] -> Document Model (structured)
     -> [Session Orchestrator]
          -> Proofreading Agent
          -> Academic Polishing Agent
          -> Optional Local Model Agent (loopback-only)
          -> User-supplied Journal Language Agent
          -> Integrity & Consistency Checks (per suggestion + document)
     -> Suggestion Set (with provenance + diffs + integrity report)
     -> [Review & Apply Gate]  (accept/reject, minimal-intervention validation)
     -> [Reconstruction & Export] -> DOCX (original preserved, backup kept)
     -> [Reporting & Audit Log]
```

## Layers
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
     (implemented, Day 4; guideline parsing in Day 7).
   - `local_model`: optional local generation agent with graceful degradation (Day 5).
   - Agents emit **suggestions**, not silent mutations.

5. **Integrity Layer (`manumint.integrity`)**
   - Blocks suggestions that change numbers, units, statistics, or citations.
   - Flags negation/direction/modality/quantity/causal/significance changes.
   - Checks abbreviation and terminology consistency; figure/table label references.
   - Implemented in Day 6; export gating is wired in later review/export phases.

6. **Review Layer (`manumint.ui`)**
   - Local review interface: diff highlighting, per-suggestion accept/reject, minimal-intervention validation.

7. **Utils (`manumint.utils`)**
   - Logging, text diffing, validation helpers, safe path handling.

## Agent Responsibilities
| Agent | Input | Output | Must NOT |
|------|-------|--------|----------|
| Proofreading | paragraph text | grammar/mechanics suggestions | rewrite correct sentences |
| Polishing | paragraph text | clarity/concision suggestions | change meaning/tone/voice; add claims |
| Local model | paragraph text + local runtime | reviewable revision or skip | use remote/paid services; invent claims |
| Journal language | text + user terms | terminology suggestions | invent requirements |
| Integrity | original + proposed + document | pass/flag/block decisions | allow numeric/unit/stat/citation changes |
| Orchestrator | document + config | ordered suggestion set + integrity report | bypass integrity gate |

## Data Flow & Invariants
- **Invariant 1:** Original document bytes are backed up before any edit.
- **Invariant 2:** Every accepted change is traceable to a suggestion + decision.
- **Invariant 3:** Integrity gate runs on every suggestion and on the document; blocking
  violations prevent unsafe suggestions from being offered.
- **Invariant 4:** No outbound network access for manuscript content; local inference is
  loopback-only and rejects remote hosts, credentials, and network helpers.
- **Invariant 5:** Reconstruction preserves structure; unmatched/unsafe edits are rejected.

## Offline & Privacy Design
- Local libraries and local model runtimes only (Ollama or llama.cpp-style commands).
- Hardware assessment and model selection are local and never trigger a download.
- Model downloads remain explicit, separate, user-initiated actions.
- The runtime guard enforces loopback endpoints and rejects network helper executables.

## Test Strategy
- **Unit tests:** config/models/agents/IO helpers/inference guards/integrity checks.
- **Integration tests:** pipeline ordering, local-model degradation, integrity gating.
- **Mocked local inference:** fake runtimes keep the suite fully offline.
- **Regression fixtures:** synthetic manuscripts + expected suggestions/metrics.
- **E2E:** synthetic DOCX round-trip and offline pipeline run.

## Non-Goals (for now)
- Cloud services, paid models, telemetry, or automatic paid fallbacks.
- Heavy agent frameworks; orchestration stays lightweight and explicit.

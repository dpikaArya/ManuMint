# Architecture — ManuMint

## Goals
A modular, local-only, free/open-source agentic pipeline that improves scientific manuscript language with **minimal intervention** while guaranteeing scientific integrity and author voice.

## High-Level Flow
```
DOCX -> [Ingestion & Preservation] -> Document Model (structured)
     -> [Pipeline Orchestrator]
          -> Proofreading Agent
          -> Academic Polishing Agent
          -> Journal Compliance Agent
          -> Integrity & Consistency Agents
     -> Suggestion Set (with provenance + diffs)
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
   - `config`: settings (editing mode, model/runtime paths, privacy guard flags).
   - `models`: dataclasses for Document, Paragraph, Suggestion, ReviewDecision, etc.
   - `session`: mode-based composition of local text agents; returns reviewable suggestions
     without mutating the source document. Integrity gates are enforced here.

3. **Agents Layer (`manumint.agents`)**
   - `base`: shared text-agent contract and numeric-preservation guard.
   - `proofreading`: deterministic spelling, punctuation, article, preposition, tense,
     agreement, and capitalization rules (implemented, Day 3).
   - `polishing`: conservative clarity/concision suggestions (implemented, Day 4).
   - `journal`: user-supplied preferred terminology only; no invented requirements
     (implemented, Day 4; guideline parsing in Day 7).
   - `integrity`: numeric/stat/unit/citation/terminology/abbreviation guards (Day 6).
   - Agents emit **suggestions**, not silent mutations.

4. **Review Layer (`manumint.ui`)**
   - Local review interface: diff highlighting, per-suggestion accept/reject, minimal-intervention validation.

5. **Utils (`manumint.utils`)**
   - Logging, text diffing, validation helpers, safe path handling.

## Agent Responsibilities
| Agent | Input | Output | Must NOT |
|------|-------|--------|----------|
| Proofreading | paragraph text | grammar/mechanics suggestions | rewrite correct sentences |
| Polishing | paragraph text | clarity/concision suggestions | change meaning/tone/voice; add claims |
| Compliance | text + user guidelines | checklist + flags | invent requirements |
| Integrity | original + proposed text | pass/flag/block decisions | allow numeric/stat/unit/citation changes |
| Orchestrator | document + config | ordered suggestion set | bypass integrity gate |

## Data Flow & Invariants
- **Invariant 1:** Original document bytes are backed up before any edit.
- **Invariant 2:** Every accepted change is traceable to a suggestion + decision.
- **Invariant 3:** Integrity gate runs before export; blocking violations stop export.
- **Invariant 4:** No network access for manuscript content (privacy guard).
- **Invariant 5:** Reconstruction preserves structure; unmatched/unsafe edits are rejected.

## Offline & Privacy Design
- Local libraries and local model runtimes only (Transformers/llama.cpp/Ollama-compatible).
- Model downloads (later phases) are explicit, separate, user-initiated; never automatic for manuscripts.
- A privacy guard prevents outbound transmission of manuscript text in processing paths.

## Test Strategy
- **Unit tests:** config/models/agents/IO helpers.
- **Integration tests:** pipeline ordering, integrity gating, accept/reject.
- **Regression fixtures:** synthetic manuscripts + expected suggestions/metrics.
- **E2E:** synthetic DOCX round-trip and offline pipeline run.
- **Property tests (where practical):** numeric/unit/citation preservation.

## Non-Goals (for now)
- Cloud services, paid models, telemetry, or automatic paid fallbacks.
- Heavy agent frameworks; orchestration stays lightweight and explicit.

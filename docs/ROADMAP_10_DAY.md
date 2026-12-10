# ManuMint — 10-Day Development Roadmap

Each day is scoped to roughly equal effort. **Only the current day is implemented per session.**
No phase is started until the previous day is verified and the owner gives explicit instruction.

> **Status:** Days 1–10 are complete (v0.1.0). The per-session rule above described development
> sequencing; this release was produced on explicit owner instruction to finish the roadmap.

## Cross-Cutting Constraints (all days)
- Local processing only. No manuscript text leaves the machine.
- Free/open-source software only. No paid APIs/models/services. No API keys.
- Minimal-intervention editing; preserve author voice, structure, numbers, statistics, units, citations, terminology, and scientific meaning.
- Every substantial change is reviewable, reversible, and auditable.
- Tests accompany each phase; working checkpoints are prioritized over new features.

## Day 1 — Foundation & Architecture
**Objective:** Establish repository, architecture, standards, tooling, and test harness.
**Deliverables:**
- Repo layout, `README.md`, `pyproject.toml`, requirements, `.gitignore`.
- Architecture document, agent responsibility map, data flow.
- 10-day roadmap, coding/testing standards.
- Environment & free-model assessment.
- Minimal package skeleton (config + CLI entry) and passing test harness.
- `CHANGELOG.md`, `PROJECT_STATUS.md`, `DAY_COMPLETION_REPORT.md`.
**Tests:** `pytest` smoke tests; lint baseline.
**Completion criteria:** Package imports; CLI prints version; tests pass; docs present; no paid/network dependencies.

## Day 2 — Manuscript Ingestion & Document Preservation
**Objective:** Safe DOCX in/out with structural fidelity.
**Deliverables:**
- DOCX reader: paragraphs, headings, tables, captions, references extraction.
- Original-document backup mechanism.
- Reconstruction/export preserving structure and formatting.
- Round-trip preservation tests on synthetic `.docx` fixtures.
**Tests:** Round-trip structural equality; backup integrity; malformed-input handling.
**Completion criteria:** Synthetic DOCX round-trips with preserved structure/format; backups verified.

## Day 3 — Grammar & Proofreading Agent
**Objective:** Spelling/punctuation/grammar corrections with minimal rewriting.
**Deliverables:**
- Local proofreading (e.g., LanguageTool local server/library where license permits, plus rules).
- Article/preposition/agreement/tense/construction corrections.
- Before/after comparison output; suggestions, not silent rewrites.
**Tests:** Curated grammar cases; no-change cases; regression fixtures.
**Completion criteria:** Grammar cases corrected; correct sentences left unchanged; comparisons produced.

## Day 4 — Academic Polishing Agent & Editing Modes
**Objective:** Clarity/concision suggestions with three editing modes.
**Deliverables:**
- Academic polishing agent (suggestion-based; conservative).
- Three modes: Proofreading, Academic polishing, Journal-specific language editing.
- Mode configuration and behavior tests.
**Tests:** Mode behavior; minimal-intervention checks; voice-preservation spot checks.
**Completion criteria:** Modes selectable and behave distinctly; suggestions reviewable.

## Day 5 — Local AI Integration & Orchestration
**Objective:** Offline local inference + simple agent coordination.
**Deliverables:**
- Hardware-aware local model evaluation/selection (Transformers and/or llama.cpp/Ollama-compatible).
- Local inference interface(s) with offline guarantees.
- Lightweight orchestration (no heavy framework) chaining agents.
**Tests:** Mocked/optional local-inference tests; offline guard tests; orchestration unit tests.
**Completion criteria:** Pipeline runs fully offline with a locally available model; graceful skip if none configured.

## Day 6 — Scientific Integrity & Consistency Agents
**Objective:** Protect meaning and internal consistency.
**Deliverables:**
- Numeric/stat/unit/citation preservation guards.
- Terminology consistency + abbreviation consistency checks.
- Figure/table reference checks; meaning-alteration flags.
**Tests:** Adversarial cases (numbers changed, units altered, citations mangled); consistency fixtures.
**Completion criteria:** Integrity violations detected and blocked/flagged before export.

## Day 7 — Journal Compliance Agent
**Objective:** Check against user-provided guidelines without inventing rules.
**Deliverables:**
- User-supplied guideline ingestion.
- Extraction of identifiable requirements; abstract/headings/keywords/spelling/reference-format checks.
- Compliance checklist generation (only from provided guidelines).
**Tests:** Guideline parsing; checklist accuracy; "unknown requirement" handling.
**Completion criteria:** Checklist strictly derived from user input; no fabricated requirements.

## Day 8 — Author Voice Preservation & Review Interface
**Objective:** Human-in-the-loop review with minimal-intervention validation.
**Deliverables:**
- Diff/highlight of additions/deletions/modifications.
- Accept/reject per suggestion; original manuscript preserved.
- Minimal-intervention validator; flag unnecessary rewrites.
**Tests:** Accept/reject flow; original preservation; rewrite-flagging heuristics.
**Completion criteria:** Users can accept/reject individually; originals intact; rewrite flags accurate.

## Day 9 — Reporting, Evaluation & Benchmarking
**Objective:** Auditable reports and evaluation.
**Deliverables:**
- Language-improvement and compliance reports.
- Accepted/rejected suggestion logging; auditable editing history.
- Evaluation datasets + regression tests; metrics for grammar accuracy, meaning/voice/integrity preservation.
**Tests:** Report generation; regression suite; metric determinism.
**Completion criteria:** Reports generated; regressions pass; history auditable.

## Day 10 — Integration, Validation & Release
**Objective:** Stable first release.
**Deliverables:**
- Full module integration; complete test suite run; critical bug fixes.
- End-to-end DOCX in/out; verified offline operation.
- Installation/startup docs; user documentation; `v0.1.0` release.
**Tests:** Full suite; E2E DOCX; offline verification; install-from-scratch check.
**Completion criteria:** All tests pass; E2E works offline; docs complete; stable release tagged.

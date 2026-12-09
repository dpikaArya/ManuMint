# Project Status — ManuMint

_Last updated: Day 1 complete._

## Current Phase
**Day 1 — Foundation & Architecture: COMPLETE.**
Day 2 has NOT been started (per instruction).

## Completed
- Repository structure and packaging (`pyproject.toml`, editable install, `manumint` console entry).
- Architecture and agent responsibility map (`docs/ARCHITECTURE.md`).
- 10-day roadmap with roughly equal daily workloads (`docs/ROADMAP_10_DAY.md`).
- Coding & testing standards (`docs/CODING_STANDARDS.md`).
- Environment and free-model assessment (`docs/ENVIRONMENT_AND_MODEL_ASSESSMENT.md`).
- Core contracts: editing modes, privacy guard (network forbidden), local model config,
  minimal-intervention default.
- Core models: `Block`, `Document`, `Suggestion`, `ReviewDecision`, `Agent` protocol.
- CLI (version/mode/privacy statement).
- Test harness (unit tests + free/local guard tests).

## Pending (next phases)
- Day 2: DOCX ingestion/preservation/reconstruction, backup, round-trip tests.
- Day 3: local proofreading agent.
- Day 4: academic polishing + three editing modes behavior.
- Day 5: offical/isolated local inference + orchestration.
- Day 6: integrity & consistency agents.
- Day 7: journal compliance agent (user-provided guidelines only).
- Day 8: review interface + minimal-intervention validation.
- Day 9: reporting/evaluation/benchmarking + audit history.
- Day 10: integration/validation/release.

## Known Issues / Constraints
- Free/paid status of hosted OpenCode models is not fully verifiable from the CLI (0 credentials
  configured at assessment). Treat only confirmed-free models as usable; never enable paid fallback.
- Python 3.14 is newer than several third-party libraries may target; later phases should pin
  versions proven compatible with Python 3.11–3.14.
- No runtime dependencies yet by design; DOCX/grammar/local-AI deps will be added when used.

## Privacy / Cost Posture
- Local-only design enforced by config contract and guard tests.
- No paid services, API keys, or network SDKs in requirements or source.
- Repository holds synthetic/non-confidential fixtures only.

## How to Resume
See the "Resume Instructions" section in `DAY_COMPLETION_REPORT.md`.

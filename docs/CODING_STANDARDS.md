# Coding & Testing Standards — ManuMint

## Language & Tooling
- Python 3.11+; type hints on public functions/methods.
- Formatting/linting: `ruff` (line length 100, rules E/F/I/B/UP).
- Tests: `pytest`.

## Style
- Small, focused modules; single responsibility.
- Explicit dataclasses/models over loose dicts at module boundaries.
- Docstrings for modules and public functions. Explain *why*, not *what*.
- No comments restating code.
- No unnecessary dependencies; prefer standard library.

## Safety & Integrity Rules (code-level)
- Never perform network I/O on manuscript content.
- Never mutate original input; operate on copies and emit suggestions.
- Validate numeric/statistical/unit/citation preservation before any apply/export.
- Keep all changes reversible and auditable (record suggestion + decision).

## Naming
- Modules/functions `snake_case`; classes `PascalCase`; constants `UPPER_SNAKE`.
- Agents suffixed by role: `ProofreadingAgent`, `IntegrityAgent`, etc.

## Error Handling
- Raise typed, specific exceptions (e.g., `DocumentIngestError`, `IntegrityViolationError`).
- Never swallow exceptions silently; log and propagate or return explicit failure states.
- Fail safe: if integrity cannot be verified, block export.

## Testing Standards
- Unit tests for every non-trivial function.
- Integration tests for pipeline ordering and gates.
- Regression fixtures for grammar/integrity/compliance behavior.
- Tests must be deterministic, offline, and use synthetic/non-confidential data only.
- No secrets or real manuscripts in the repo.

## Privacy
- Sample/fixture data must be synthetic.
- No telemetry, no external calls in test or runtime paths for manuscript text.

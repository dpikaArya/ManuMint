# Changelog

All notable changes to ManuMint are documented here. Format loosely follows Keep a Changelog.

## [Unreleased]

### Added — Day 1 (Foundation & Architecture)
- Initial repository layout (`src/manumint`, `docs`, `tests`, `scripts`).
- `pyproject.toml` (setuptools, ruff, pytest config) and console entry `manumint`.
- Runtime/dev requirements (no paid or network SDK dependencies).
- Documentation: README, 10-day roadmap, architecture, agent responsibility map/data flow,
  coding & testing standards, environment & free-model assessment.
- Core contracts: `EditingMode`, `PrivacyConfig` (network forbidden), `ModelConfig` (local runtime),
  `ManuMintConfig` (minimal intervention default).
- Core models: `Block`, `Document`, `Suggestion`, `ReviewDecision`, `Agent` protocol.
- CLI exposing version, editing mode, and local-only privacy statement.
- Test harness: config, models, CLI, and free/local guard tests.
- `PROJECT_STATUS.md`, `CHANGELOG.md`, `DAY_COMPLETION_REPORT.md`.

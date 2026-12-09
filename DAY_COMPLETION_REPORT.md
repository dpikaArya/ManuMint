# Day 3 & Day 4 Completion Report — ManuMint

_Date: 2026-12-09_ · _Phases: Day 3 (Grammar & Proofreading) + Day 4 (Academic Polishing &
Editing Modes)_ · _Status: COMPLETE_

## Part A — Day 3: Grammar & Proofreading Agent

### What Was Created
- `src/manumint/agents/base.py`
  - `BaseTextAgent` contract: reviews one block, emits one reviewable whole-block suggestion.
  - `ReviewResult`, `TextEditingAgent` protocol, `match_case` helper.
  - Numeric-preservation guard: a suggestion is dropped if numeric tokens change.
- `src/manumint/agents/proofreading.py`
  - Curated spelling map (~70 common misspellings) with case preservation.
  - Multiword corrections (`could of` → `could have`, etc.).
  - Repeated-word removal with legitimate-exception list (`had had`, `that that`).
  - a/an article correction with vowel/silent-h/“you-sound” handling.
  - Preposition fixes (`depend of` → `depend on`, `based off` → `based on`, `associated to`
    → `associated with`, `in the basis of` → `on the basis of`, `despite of` → `despite`).
  - Tense fixes (`have showed` → `have shown`, `was showed` → `was shown`, `has be` → `has been`).
  - Plural subject-verb agreement (`the results shows` → `the results show`).
  - Punctuation spacing (space before punctuation removed; space after comma/semicolon/colon added).
  - Conservative paragraph-start capitalization with scientific lowercase exceptions
    (`pH`, `p53`, `mRNA`, `e.g.`, etc.).
  - Skips headings, tables, and reference lists.
- `src/manumint/utils/compare.py`
  - Word-level inline diff (`[-deleted-]`, `{+added+}`) and `format_before_after`.
- `src/manumint/utils/validate.py`
  - Numeric and bracketed-citation token extraction/preservation checks.

### Design note (free/local constraint)
LanguageTool was **not** bundled: the practical Python wrapper downloads a Java engine and
can require network/server setup. To keep the application fully local, free, and dependency-light,
Day 3 uses deterministic high-precision rules. The agent contract allows a local LanguageTool
backend to be added later without changing the pipeline.

### Tests (Day 3)
- `tests/test_proofreading.py`: 28 tests (spelling, articles, prepositions, tense, agreement,
  punctuation, capitalization, no-change, multi-fix merge, number preservation, protected blocks).
- `tests/test_compare.py`: 3 tests (equal text, deletions/additions, before/after view).

---

## Part B — Day 4: Academic Polishing Agent & Editing Modes

### What Was Created
- `src/manumint/agents/polishing.py`
  - Conservative clarity/concision rules: `in order to`→`to`, `due to the fact that`→`because`,
    `prior to`→`before`, `subsequent to`→`after`, `the majority of`→`most`,
    `a large number of`→`many`, `has the ability to`→`can`, `whether or not`→`whether`,
    `with regard to`→`regarding`, nominalizations (`conducted an analysis of`→`analyzed`),
    `utilize`→`use` forms. Suggestions only; tables/references untouched.
- `src/manumint/agents/journal.py`
  - `JournalProfile(preferred_terms=...)`: user-supplied terminology only.
  - `JournalLanguageAgent`: case-preserving word-boundary substitution, kind `compliance`.
  - Raises on empty source/target terms. No inferred or invented journal rules.
- `src/manumint/core/session.py`
  - `EditingSession` with three distinct modes:
    1. `proofreading` → proofreading agent.
    2. `academic_polishing` → proofreading + polishing.
    3. `journal_specific` → proofreading + polishing + user-supplied journal terms.
  - Sequential per-block composition; merged reasons; combined suggestion kind
    (compliance > clarity > grammar); numbers and citations preserved; source never mutated.
  - `EditingResult` carries mode, agent names, and suggestions.
- `scripts/proofread.py`: read-only local runner printing mode, agents, and before/after diffs.
- Lazy orchestration export in `core/__init__` to avoid an import cycle with agents.

### Tests (Day 4)
- `tests/test_polishing.py`: 9 tests (phrase replacements, utilize, no-change, protected blocks,
  suggestion kind, number preservation).
- `tests/test_session.py`: 8 tests (mode composition, distinctness, journal term application,
  journal profile requirement, protected blocks, source immutability, no-change document).

---

## Overall Test Results
Tooling: local venv, editable install, `pytest`, `ruff`, manual script run.

```
83 passed in ~1.9s
ruff check src tests -> All checks passed.

backup 4 · cli 3 · compare 3 · config 5 · docx_ingest 8 · docx_roundtrip 10
guards 2 · models 3 · polishing 9 · proofreading 28 · session 8
```

Manual run on a synthetic DOCX (`scripts/proofread.py`):
- proofreading: fixed `teh`, `results shows`, and `have showed`; left correct sentence unchanged.
- academic: additionally `In order to`→`To` and `utilized`→`used`; source file unchanged.
- Word-level diff rendered as `[-teh-] {+The+} results [-shows-] {+show+} a clear trend.`

## What Remains Incomplete
Day 5–10 (by design): local model inference and orchestration hardening, integrity/consistency
agents, journal guideline parsing/compliance checklist, review UI, reporting/evaluation,
integration/release.

## Estimated Free-Model Capacity Used
- Usage quotas are not exposed by the CLI; 0 provider credentials configured.
- Work used local commands, local Python libraries, and local tests only.
- No paid service was invoked; no LanguageTool download; no manuscript content left the machine.

## Resume Instructions (Day 5)
Paste this to continue:

> Proceed with DAY 5 only. Implement local AI integration and lightweight orchestration:
> evaluate hardware-appropriate open-weight models available locally (Ollama/llama.cpp-compatible
> or Transformers), build a local-only inference interface with an offline privacy guard, and
> coordinate the existing proofreading/polishing agents without a heavy framework. Provide graceful
> degradation when no local model is configured, and never call paid or remote services. Use mocks
> for tests so the suite stays offline. Run tests, then update CHANGELOG.md, PROJECT_STATUS.md, and
> DAY_COMPLETION_REPORT.md. Do not start Day 6.

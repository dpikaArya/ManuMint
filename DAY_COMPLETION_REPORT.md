# Day 5 & Day 6 Completion Report — ManuMint

_Date: 2026-12-09_ · _Phases: Day 5 (Local AI Integration & Orchestration) + Day 6
(Scientific Integrity & Consistency Agents)_ · _Status: COMPLETE_

## Part A — Day 5: Local AI Integration & Orchestration

### What Was Created
- `src/manumint/inference/hardware.py`
  - `HardwareProfile` / `GpuInfo`: CPU count, system memory (Windows, Linux, macOS), optional
    NVIDIA GPU detection via local `nvidia-smi`.
  - `ModelRecommendation` + `recommend_model`: conservative parameter budget by memory/GPU.
  - `select_model_for_hardware`: picks the largest installed model within budget.
  - `format_hardware_summary`.
- `src/manumint/inference/runtime.py`
  - `ensure_loopback_endpoint`: only `http` on `127.0.0.0/8`, `localhost`, or `::1`; rejects
    credentials, paths, queries, fragments, and remote hosts.
  - `OllamaRuntime`: local `/api/tags` discovery and `/api/generate` inference; verifies the
    requested model is installed; maps connection/JSON/empty-output failures to typed errors.
  - `CommandRuntime`: runs a local executable with the prompt on stdin; rejects network helper
    executables and URL arguments; handles missing executables, nonzero exits, and timeouts.
  - `build_local_runtime`: factory for `ollama` or `command` / `llama.cpp` settings.
- `src/manumint/agents/local_model.py`
  - `LocalModelAgent`: prompt includes explicit preservation instructions and manuscript tags;
    cleans code fences/labels; returns a reviewable suggestion or unchanged text.
  - Graceful degradation when unavailable or when generation fails.
- `src/manumint/core/config.py`
  - `ModelConfig` gained `host`, `command`, and `timeout_s`; `ManuMintConfig` gained explicit
    `use_local_model` (default `False`).
- `src/manumint/core/session.py`
  - Optional local model runs after deterministic agents (before user-supplied journal terms).
  - Enable/skip state is recorded in `EditingResult.notes`; nothing crashes when no model is
    configured.
- `scripts/local_check.py`
  - Prints hardware, recommendation, runtime/model availability, installed Ollama models,
    suggested in-budget model, and optional synthetic generation.

### Tests (Day 5)
- `tests/test_hardware.py` (5): memory tiers, GPU budget, model selection, summary.
- `tests/test_runtime.py` (17): loopback acceptance/rejection, mocked Ollama discovery/generation,
  missing model/daemon, invalid JSON, command runtime success/failure/missing executable,
  network-helper rejection, factory behavior.
- `tests/test_local_model.py` (10): output cleaning, unavailable/error degradation, session
  composition/notes, and blocking of numeric/unit-changing local edits.
- `tests/test_config.py` (+2): local-model opt-in, command normalization, metadata validation.

### Day 5 Manual Validation
- Detected hardware: Windows, 4 logical cores, 15.8 GB RAM, no GPU reported.
- Recommended tier: medium (up to ~8B).
- Installed Ollama models: `qwen2.5-coder:7b`, `nomic-embed-text:latest`, `llama3.2:latest`;
  suggested in-budget model: `qwen2.5-coder:7b`.
- Real local generation with `llama3.2:latest` on a synthetic prompt:
  "The results shows a clear trend in 42 samples." -> "The results show a clear trend in 42 samples."
- Full session run with `use_local_model=True`:
  - agents: `('proofreading', 'polishing', 'local_model')`
  - proposal preserved `42`; no rejected edits; no integrity issues.
- No download and no remote endpoint was used.

---

## Part B — Day 6: Scientific Integrity & Consistency Agents

### What Was Created
- `src/manumint/integrity/models.py`
  - `Severity` (`info`/`warning`/`error`), `IssueCode`, `IntegrityIssue`, `IntegrityReport`.
  - `IntegrityReport.blocking`, `.ok`, `.errors`, `.warnings`, `.for_block`, `.merge`,
    `.deduplicated`.
- `src/manumint/integrity/checks.py`
  - `check_change(original, proposed)`:
    - **Blocking errors:** numeric tokens, measured units, statistical expressions
      (`p < 0.05`, `n = 42`, `95% CI`), numeric citations, author-year citations.
    - **Warnings:** negation count, direction/comparison terms, modality, quantity language,
      causal vs associative language, significance language.
  - `check_document(document)`:
    - Abbreviation defined with conflicting expansions (error).
    - Abbreviation used before definition (warning); defined but unused (info).
    - Inconsistent term variants (`data set`/`dataset`, `e-mail`/`email`, etc.) (warning).
    - Missing referenced figure/table (error), duplicate captions (error), unreferenced
      caption (warning).
  - `IntegrityChecker`: facade for change, document, and combined checks.
- `src/manumint/utils/validate.py`
  - Added `unit_tokens`, `units_preserved`, `stats_tokens`, `stats_preserved`; expanded
    `citation_tokens` to include numeric, parenthetical author-year, and narrative citations.
- `src/manumint/core/session.py`
  - Runs `check_change` on every candidate proposal; blocking reports prevent the suggestion
    and populate `EditingResult.rejected`.
  - Document checks populate `EditingResult.integrity`; warnings from accepted suggestions are
    retained.
- `scripts/integrity_check.py`: read-only DOCX report; optional `--mode` also checks proposals.

### Tests (Day 6)
- `tests/test_validate.py` (6): numeric ordering, measurements, unit changes, stats, citation
  styles, author-year changes.
- `tests/test_integrity.py` (16): safe polish, blocking numeric/unit/stat/citation changes,
  all meaning flags, abbreviation conflict/use-before-definition/unused, term variants,
  missing/duplicate/unreferenced labels, valid figure reference, combined checker.
- `tests/test_session.py` (+1): session attaches document-level blocking integrity issues.

### Day 6 Manual Validation
`scripts/integrity_check.py` on a synthetic DOCX reported:
- `abbreviation_conflict`: `SOC` expanded as both "soil organic carbon" and "soil organic matter".
- `missing_figure_or_table`: `Figure 2` referenced but no matching caption.
- `unreferenced_figure_or_table`: `Figure 1` caption without an in-text reference.
- Exit status `1` because blocking errors were present.

---

## Overall Test Results
Tooling: local venv, editable install, `pytest`, `ruff`.

```
142 passed in ~4s
ruff check src tests scripts -> All checks passed.

backup 4 · cli 3 · compare 3 · config 7 · docx_ingest 8 · docx_roundtrip 10
guards 2 · hardware 5 · integrity 17 · local_model 11 · models 3 · polishing 9
proofreading 28 · runtime 17 · session 9 · validate 6
```

## What Remains Incomplete
Day 7–10 (by design): journal guideline parsing/compliance checklist, review/apply UI and
export gating, reporting/evaluation/audit, and final integration/release.

## Estimated Free-Model Capacity Used
- Usage quotas are not exposed by the CLI; 0 provider credentials configured.
- Day 5/6 implementation used local commands, local Python libraries, and local tests only.
- Local inference used an already installed Ollama model on synthetic text only.
- No paid service or remote inference was invoked.

## Resume Instructions (Day 7)
Paste this to continue:

> Proceed with DAY 7 only. Implement the journal compliance agent strictly from user-provided
> guideline documents: ingest local text/DOCX guidelines, extract only explicitly stated
> requirements (abstract, headings, keywords, spelling, reference format), generate a checklist,
> and flag unknown/unparseable requirements rather than inventing rules. Integrate the compliance
> agent with the existing editing session and integrity checks without remote services. Use
> synthetic guideline fixtures in tests. Run tests, then update CHANGELOG.md, PROJECT_STATUS.md,
> and DAY_COMPLETION_REPORT.md. Do not start Day 8.

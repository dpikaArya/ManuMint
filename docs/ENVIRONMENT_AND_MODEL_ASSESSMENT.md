# Environment & Free-Model Assessment (Day 1)

## Development Environment (observed)
- OS: Windows (win32), shell: PowerShell 5.1.
- Python: 3.14.7 (project targets >=3.11).
- Git: 2.54.0.
- Node.js: v24.19.0.
- OpenCode CLI: v1.19.5.
- Ollama: installed at `C:\Users\...\AppData\Local\Programs\Ollama\ollama.exe` (runtime may be used in Day 5 for local inference).
- llama.cpp CLI: not found in PATH.

## OpenCode Model Capacity (observed via `opencode models`)
Models visible to the CLI:
- `opencode/big-pickle` (current active model; not labeled free)
- `opencode/deepseek-v4.1-flash-free`
- `opencode/flint-40b-free`
- `opencode/hy4-flash-free`
- `opencode/iceman-free`
- `opencode/mimo-v2.6-flash-free`
- `opencode/muse-ember-1.1-free`
- `opencode/nemotron-3.5-lightning-free`
- `opencode/nemotron-3.5-super-vl-free`
- `opencode/seaglass-alpha-free`
- `opencode/subq-savant-1.4-free`
- `opencode/tidepool-alpha-free`
- `opencode/tinsel-alpha-free`

### Free/Paid Caveat
A model appearing in the list, or carrying a `-free` suffix, is **not proof** it is free to use for a given account.
Free status must be confirmed per-account (provider listing/usage quota) before relying on it.
**No paid fallback, credits, or automatic paid switching may be enabled.**

## Provider Credentials (observed)
- `opencode providers list`: 0 credentials configured at assessment time.

## Development-Time Model Policy
- Coding may use an available free coding model where confirmed free.
- **Never** send actual/confidential manuscripts, datasets, or unpublished results to any hosted model.
- This repository contains only synthetic/non-confidential fixtures.

## Application Runtime Policy (product)
- Manuscript processing uses **local** libraries and **local** model runtimes only (Transformers / llama.cpp / Ollama-compatible).
- No paid APIs, no API keys, no outbound manuscript transmission.
- Model acquisition (later) is an explicit, separate user action; not part of manuscript processing.

## Notes for Day 5 (Local AI)
- Prefer hardware-aware selection; validate with `ollama` locally.
- Provide graceful degradation when no local model is configured (rules-only modes still work).

## Day 5 Validation (observed)
- Detected hardware: Windows, 4 logical CPU cores, 15.8 GB system memory, no GPU reported.
- Recommended tier: medium (up to ~8B parameters).
- Local Ollama models present: `qwen2.5-coder:7b`, `nomic-embed-text:latest`,
  `llama3.2:latest`.
- `scripts/local_check.py` reported the runtime/model available and suggested
  `qwen2.5-coder:7b` as the largest installed model within budget.
- Real local generation with `llama3.2:latest` succeeded on a synthetic prompt:
  "The results shows..." -> "The results show...".
- A full `EditingSession` with `use_local_model=True` ran offline, added the `local_model`
  agent after deterministic agents, preserved `42`, and returned no integrity issues.
- Test suite uses fake runtimes/monkeypatched loopback responses, so automated runs stay
  fully offline.

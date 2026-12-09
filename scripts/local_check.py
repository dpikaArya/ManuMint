"""Inspect local hardware, discover Ollama models, and optionally generate text.

Examples:
    python scripts/local_check.py
    python scripts/local_check.py --runtime ollama --model llama3.2:latest
    python scripts/local_check.py --runtime ollama --model llama3.2:latest \
        --generate "The results shows a clear trend."

Everything runs locally; no remote endpoint or model download is used.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from manumint.core.config import ModelConfig  # noqa: E402
from manumint.inference import (  # noqa: E402
    LocalRuntimeError,
    OllamaRuntime,
    build_local_runtime,
    detect_hardware,
    format_hardware_summary,
    recommend_model,
    select_model_for_hardware,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="local_check", description=__doc__)
    parser.add_argument("--runtime", choices=["ollama", "command"])
    parser.add_argument("--model", help="Local model name (Ollama) or label.")
    parser.add_argument("--host", default="http://127.0.0.1:11434")
    parser.add_argument("--command", nargs="+", help="Local command for a llama.cpp-style runtime.")
    parser.add_argument("--generate", help="Optional synthetic prompt to run locally.")
    parser.add_argument("--max-tokens", type=int, default=64)
    args = parser.parse_args(argv)

    profile = detect_hardware()
    recommendation = recommend_model(profile)
    print(format_hardware_summary(profile))
    print(f"Recommended tier: {recommendation.tier} (<= {recommendation.max_parameters_b:g}B)")
    print(f"Recommendation basis: {recommendation.rationale}")

    if args.runtime is None:
        print("No runtime requested; hardware assessment only.")
        return 0

    config = ModelConfig(
        runtime=args.runtime,
        model_name=args.model,
        host=args.host,
        command=tuple(args.command or ()),
    )
    try:
        runtime = build_local_runtime(config)
    except ValueError as exc:
        parser.error(str(exc))
    if runtime is None:
        parser.error("A runtime and model/command are required.")

    print(f"Runtime: {runtime.name}")
    if not runtime.is_available():
        print("Runtime/model is not available locally. Nothing was downloaded.")
        return 1

    print("Runtime/model is available locally.")
    if isinstance(runtime, OllamaRuntime):
        models = runtime.list_models()
        print(f"Installed models: {', '.join(models) if models else '(none)'}")
        selection = select_model_for_hardware(recommendation, models)
        if selection:
            print(f"Suggested installed model: {selection}")

    if args.generate:
        try:
            output = runtime.generate(args.generate, max_tokens=args.max_tokens)
        except LocalRuntimeError as exc:
            print(f"Generation failed: {exc}")
            return 1
        print("--- local generation (synthetic prompt only) ---")
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

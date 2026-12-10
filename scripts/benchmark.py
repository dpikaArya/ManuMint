"""Run the local regression benchmark over the evaluation dataset.

Examples:
    python scripts/benchmark.py
    python scripts/benchmark.py --strict
    python scripts/benchmark.py --dataset my_cases.json --json-output report.json

The dataset ships with the package and contains only synthetic text. No network
access is used and no manuscript content leaves the machine.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from manumint.evaluation import (  # noqa: E402
    EvaluationError,
    load_cases,
    load_default_cases,
    run_benchmark,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="benchmark", description=__doc__)
    parser.add_argument("--dataset", type=Path, help="Local JSON evaluation dataset.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of a summary.")
    parser.add_argument("--json-output", type=Path, help="Also write the JSON result to a file.")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero on any mismatch, false positive/negative, or integrity loss.",
    )
    args = parser.parse_args(argv)

    try:
        cases = load_cases(args.dataset) if args.dataset else load_default_cases()
        report = run_benchmark(cases)
    except EvaluationError as exc:
        print(f"Benchmark error: {exc}", file=sys.stderr)
        return 2

    if args.json_output:
        try:
            args.json_output.parent.mkdir(parents=True, exist_ok=True)
            args.json_output.write_text(report.to_json() + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"Could not write benchmark JSON: {exc}", file=sys.stderr)
            return 1
        print(f"Wrote benchmark JSON: {args.json_output}", file=sys.stderr)

    print(report.to_json() if args.json else report.render())

    if args.strict:
        clean = report.failed == 0 and report.all_preserved
        return 0 if clean else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

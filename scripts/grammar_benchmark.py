# ruff: noqa: E501
"""Run ManuMint grammar benchmark case(s).

Usage:
  python scripts/grammar_benchmark.py
  python scripts/grammar_benchmark.py --case tests/fixtures/grammar/benchmark_case_001.json
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from manumint.evaluation.grammar_benchmark import run_grammar_benchmark


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--case", default="tests/fixtures/grammar/benchmark_case_001.json")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    report = run_grammar_benchmark(args.case)
    if args.json:
        print(report.to_json())
    else:
        print(f"Case: {report.case_id}")
        print(f"Expected: {report.total_expected}")
        print(f"TP={report.true_positives} FP={report.false_positives} FN={report.false_negatives}")
        print(f"Precision={report.precision:.3f} Recall={report.recall:.3f} F1={report.f1:.3f}")
        if report.missed:
            print("Missed:")
            for m in report.missed:
                print(f" - {m}")
        if report.false_positive_examples:
            print("False positives:")
            for fp in report.false_positive_examples:
                print(f" - {fp}")
        print("By category:")
        for k, v in report.by_category.items():
            print(f" - {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

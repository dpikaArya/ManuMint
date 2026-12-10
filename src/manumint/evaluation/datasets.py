"""Load the synthetic, non-confidential evaluation dataset."""

from __future__ import annotations

import json
from pathlib import Path

from manumint.evaluation.models import BenchmarkCase

DEFAULT_CASES_PATH = Path(__file__).parent / "data" / "evaluation_cases.json"


class EvaluationError(ValueError):
    """Raised when an evaluation dataset is missing or malformed."""


def parse_cases(payload: object) -> tuple[BenchmarkCase, ...]:
    """Validate a decoded JSON payload and return benchmark cases."""
    if not isinstance(payload, list):
        raise EvaluationError("Evaluation dataset must be a JSON list of cases.")
    cases: list[BenchmarkCase] = []
    seen: set[str] = set()
    for entry in payload:
        if not isinstance(entry, dict):
            raise EvaluationError("Each evaluation case must be a JSON object.")
        case = BenchmarkCase.from_dict(entry)
        if not case.id or not case.mode or not case.text or not case.expected:
            raise EvaluationError(
                "Each evaluation case needs a non-empty id, mode, text, and expected value."
            )
        if case.id in seen:
            raise EvaluationError(f"Duplicate evaluation case id: {case.id}")
        seen.add(case.id)
        cases.append(case)
    if not cases:
        raise EvaluationError("Evaluation dataset is empty.")
    return tuple(cases)


def load_cases(path: str | Path) -> tuple[BenchmarkCase, ...]:
    """Read and validate a local JSON evaluation dataset."""
    source = Path(path)
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except OSError as exc:
        raise EvaluationError(f"Could not read evaluation dataset: {source}") from exc
    except json.JSONDecodeError as exc:
        raise EvaluationError(f"Invalid JSON in evaluation dataset: {source}") from exc
    return parse_cases(payload)


def load_default_cases() -> tuple[BenchmarkCase, ...]:
    """Load the evaluation dataset shipped with the package."""
    return load_cases(DEFAULT_CASES_PATH)

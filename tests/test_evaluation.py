"""Tests for the local evaluation dataset and regression benchmark."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from manumint.core.config import EditingMode
from manumint.core.models import Document, Suggestion, SuggestionKind
from manumint.core.session import EditingResult
from manumint.evaluation import (
    BenchmarkCase,
    BenchmarkReport,
    EvaluationError,
    load_cases,
    load_default_cases,
    parse_cases,
    run_benchmark,
)


class _NoopSession:
    def propose(self, document: Document) -> EditingResult:
        del document
        return EditingResult(
            mode=EditingMode.PROOFREADING,
            agents=(),
            suggestions=(),
        )


def _noop_factory(case: BenchmarkCase) -> _NoopSession:
    del case
    return _NoopSession()


def test_default_dataset_loads_and_is_unique() -> None:
    cases = load_default_cases()
    assert len(cases) == 12
    assert len({case.id for case in cases}) == len(cases)
    assert {case.mode for case in cases} == {"proofreading", "academic_polishing"}
    assert any(case.expects_change for case in cases)
    assert any(not case.expects_change for case in cases)


def test_default_benchmark_passes_without_regressions() -> None:
    report = run_benchmark()
    assert report.total == 12
    assert report.failed == 0
    assert report.accuracy == 1.0
    assert report.false_positives == 0
    assert report.false_negatives == 0
    assert report.mismatches == 0
    assert report.all_preserved


def test_benchmark_flags_false_positive() -> None:
    case = BenchmarkCase(
        id="unexpected-change",
        mode="proofreading",
        text="teh results shows a clear trend.",
        expected="teh results shows a clear trend.",
    )
    report = run_benchmark([case])
    result = report.results[0]
    assert not result.passed
    assert result.changed
    assert result.false_positive
    assert report.false_positives == 1


def test_benchmark_flags_false_negative() -> None:
    case = BenchmarkCase(
        id="missed-edit",
        mode="proofreading",
        text="teh sample.",
        expected="The sample.",
    )
    report = run_benchmark([case], session_factory=_noop_factory)
    result = report.results[0]
    assert not result.passed
    assert not result.changed
    assert result.false_negative
    assert report.false_negatives == 1


def test_benchmark_detects_number_loss() -> None:
    case = BenchmarkCase(
        id="drops-number",
        mode="proofreading",
        text="We used 42 samples.",
        expected="We used samples.",
    )

    class _DropNumber:
        def propose(self, document: Document) -> EditingResult:
            block = document.blocks[0]
            suggestion = Suggestion(
                block_index=block.index,
                kind=SuggestionKind.GRAMMAR,
                original=block.text,
                proposed="We used samples.",
                reason="test",
                agent="stub",
            )
            return EditingResult(
                mode=EditingMode.PROOFREADING,
                agents=("stub",),
                suggestions=(suggestion,),
            )

    report = run_benchmark([case], session_factory=lambda _case: _DropNumber())
    assert report.results[0].passed
    assert not report.results[0].integrity_preserved
    assert not report.all_preserved


def test_benchmark_report_json_roundtrip() -> None:
    report = run_benchmark()
    payload = json.loads(report.to_json())
    assert payload["total"] == report.total
    assert payload["accuracy"] == report.accuracy
    assert len(payload["results"]) == report.total
    assert isinstance(BenchmarkReport(report.results), BenchmarkReport)


def test_parse_cases_rejects_malformed_payloads() -> None:
    with pytest.raises(EvaluationError):
        parse_cases({"not": "a list"})
    with pytest.raises(EvaluationError):
        parse_cases([{"id": "x"}])
    with pytest.raises(EvaluationError):
        parse_cases([])
    duplicate = {
        "id": "same",
        "mode": "proofreading",
        "text": "a",
        "expected": "b",
    }
    with pytest.raises(EvaluationError):
        parse_cases([duplicate, dict(duplicate)])


def test_load_cases_reports_missing_file(tmp_path: Path) -> None:
    with pytest.raises(EvaluationError):
        load_cases(tmp_path / "missing.json")

"""Deterministic evaluation and regression benchmarking for the local pipeline."""

from __future__ import annotations

import difflib
import re
from collections.abc import Callable, Sequence

from manumint.core.config import EditingMode, ManuMintConfig
from manumint.core.models import Block, BlockKind, Document
from manumint.core.session import EditingSession
from manumint.evaluation.datasets import EvaluationError, load_default_cases
from manumint.evaluation.models import BenchmarkCase, BenchmarkReport, CaseResult
from manumint.utils.validate import (
    citations_preserved,
    numbers_preserved,
    stats_preserved,
    units_preserved,
)

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:['\u2019-][A-Za-z0-9]+)*")

SessionFactory = Callable[[BenchmarkCase], EditingSession]


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.casefold())


def _change_ratio(original: str, proposed: str) -> float:
    old = _tokens(original)
    new = _tokens(proposed)
    if not old and not new:
        return 0.0
    matcher = difflib.SequenceMatcher(a=old, b=new, autojunk=False)
    added = 0
    removed = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag in {"replace", "delete"}:
            removed += i2 - i1
        if tag in {"replace", "insert"}:
            added += j2 - j1
    denominator = max(len(old), len(new), 1)
    return round(max(added, removed) / denominator, 3)


def _default_session(case: BenchmarkCase) -> EditingSession:
    try:
        mode = EditingMode(case.mode)
    except ValueError as exc:
        raise EvaluationError(f"Unknown editing mode in case {case.id}: {case.mode}") from exc
    if mode is EditingMode.JOURNAL_SPECIFIC:
        raise EvaluationError(
            f"Case {case.id} uses journal_specific mode; provide a session_factory."
        )
    return EditingSession(ManuMintConfig(editing_mode=mode))


def _evaluate_case(case: BenchmarkCase, session: EditingSession) -> CaseResult:
    document = Document(blocks=[Block(BlockKind.PARAGRAPH, case.text, 0)])
    result = session.propose(document)
    suggestion = result.suggestions[0] if result.suggestions else None
    output = suggestion.proposed if suggestion is not None else case.text

    changed = output != case.text
    passed = output == case.expected
    false_positive = not passed and case.expected == case.text and changed
    false_negative = not passed and case.expected != case.text and not changed
    preserved = (
        numbers_preserved(case.text, output)
        and units_preserved(case.text, output)
        and stats_preserved(case.text, output)
        and citations_preserved(case.text, output)
    )
    reasons = (suggestion.reason,) if suggestion is not None else ()
    return CaseResult(
        case_id=case.id,
        mode=case.mode,
        category=case.category,
        original=case.text,
        expected=case.expected,
        output=output,
        changed=changed,
        passed=passed,
        false_positive=false_positive,
        false_negative=false_negative,
        integrity_preserved=preserved,
        change_ratio=_change_ratio(case.text, output),
        reasons=reasons,
    )


def run_benchmark(
    cases: Sequence[BenchmarkCase] | None = None,
    *,
    session_factory: SessionFactory | None = None,
) -> BenchmarkReport:
    """Run every evaluation case through the local pipeline deterministically."""
    dataset = tuple(cases) if cases is not None else load_default_cases()
    factory = session_factory or _default_session
    results = tuple(_evaluate_case(case, factory(case)) for case in dataset)
    return BenchmarkReport(results=results)

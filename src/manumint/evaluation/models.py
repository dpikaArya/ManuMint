"""Models for the local evaluation dataset and benchmark results."""

from __future__ import annotations

import json
from dataclasses import dataclass


@dataclass(frozen=True)
class BenchmarkCase:
    """One synthetic evaluation case with an expected output."""

    id: str
    mode: str
    text: str
    expected: str
    category: str = ""
    notes: str = ""

    @property
    def expects_change(self) -> bool:
        return self.expected != self.text

    def as_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "mode": self.mode,
            "text": self.text,
            "expected": self.expected,
            "category": self.category,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> BenchmarkCase:
        return cls(
            id=str(data.get("id", "")),
            mode=str(data.get("mode", "")),
            text=str(data.get("text", "")),
            expected=str(data.get("expected", "")),
            category=str(data.get("category", "")),
            notes=str(data.get("notes", "")),
        )


@dataclass(frozen=True)
class CaseResult:
    """The measured outcome of one benchmark case."""

    case_id: str
    mode: str
    category: str
    original: str
    expected: str
    output: str
    changed: bool
    passed: bool
    false_positive: bool
    false_negative: bool
    integrity_preserved: bool
    change_ratio: float
    reasons: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, object]:
        return {
            "case_id": self.case_id,
            "mode": self.mode,
            "category": self.category,
            "original": self.original,
            "expected": self.expected,
            "output": self.output,
            "changed": self.changed,
            "passed": self.passed,
            "false_positive": self.false_positive,
            "false_negative": self.false_negative,
            "integrity_preserved": self.integrity_preserved,
            "change_ratio": self.change_ratio,
            "reasons": list(self.reasons),
        }


@dataclass(frozen=True)
class BenchmarkReport:
    """Deterministic metrics over an evaluation dataset."""

    results: tuple[CaseResult, ...]

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def passed(self) -> int:
        return sum(1 for result in self.results if result.passed)

    @property
    def failed(self) -> int:
        return self.total - self.passed

    @property
    def accuracy(self) -> float:
        return round(self.passed / self.total, 3) if self.total else 0.0

    @property
    def false_positives(self) -> int:
        return sum(1 for result in self.results if result.false_positive)

    @property
    def false_negatives(self) -> int:
        return sum(1 for result in self.results if result.false_negative)

    @property
    def mismatches(self) -> int:
        return sum(
            1
            for result in self.results
            if not result.passed and not result.false_positive and not result.false_negative
        )

    @property
    def preserved(self) -> int:
        return sum(1 for result in self.results if result.integrity_preserved)

    @property
    def preservation_rate(self) -> float:
        return round(self.preserved / self.total, 3) if self.total else 0.0

    @property
    def all_preserved(self) -> bool:
        return self.preserved == self.total

    @property
    def mean_change_ratio(self) -> float:
        ratios = [result.change_ratio for result in self.results if result.changed]
        return round(sum(ratios) / len(ratios), 3) if ratios else 0.0

    def as_dict(self) -> dict[str, object]:
        return {
            "total": self.total,
            "passed": self.passed,
            "failed": self.failed,
            "accuracy": self.accuracy,
            "false_positives": self.false_positives,
            "false_negatives": self.false_negatives,
            "mismatches": self.mismatches,
            "preserved": self.preserved,
            "preservation_rate": self.preservation_rate,
            "all_preserved": self.all_preserved,
            "mean_change_ratio": self.mean_change_ratio,
            "results": [result.as_dict() for result in self.results],
        }

    def to_json(self) -> str:
        return json.dumps(self.as_dict(), ensure_ascii=False, indent=2, sort_keys=True)

    def render(self) -> str:
        lines = [
            "ManuMint benchmark",
            (
                f"Cases: {self.total} | passed {self.passed} | failed {self.failed} | "
                f"accuracy {round(self.accuracy * 100)}%"
            ),
            (
                f"False positives: {self.false_positives} | "
                f"False negatives: {self.false_negatives} | mismatches: {self.mismatches}"
            ),
            f"Integrity preserved: {self.preserved}/{self.total}",
            f"Mean change ratio (changed cases): {round(self.mean_change_ratio * 100)}%",
        ]
        for result in self.results:
            if result.passed:
                continue
            lines.append(
                f"[FAIL] {result.case_id} ({result.mode}) expected {result.expected!r} "
                f"got {result.output!r}"
            )
        return "\n".join(lines)

"""Serializable models for local editing reports and audit history.

Reports are written to disk only on the local machine. Suggestion text is
redacted by default: each record always carries hashes and lengths, so an audit
trail stays verifiable without storing manuscript prose unless the caller opts
in.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

REPORT_SCHEMA = "manumint-report/v1"


def _mapping(value: object) -> dict[str, object]:
    return dict(value) if isinstance(value, dict) else {}


def _text(value: object) -> str:
    return "" if value is None else str(value)


def _int(value: object) -> int:
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0


def _float(value: object) -> float:
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.0


@dataclass(frozen=True)
class SuggestionRecord:
    """One suggestion, its decision, and minimal-intervention evidence."""

    block_index: int
    kind: str
    agent: str
    reason: str
    decision: str
    change_ratio: float
    flagged: bool
    added_words: int
    removed_words: int
    original_sha256: str
    proposed_sha256: str
    original_chars: int
    proposed_chars: int
    original_text: str = ""
    proposed_text: str = ""

    def as_dict(self) -> dict[str, object]:
        return {
            "block_index": self.block_index,
            "kind": self.kind,
            "agent": self.agent,
            "reason": self.reason,
            "decision": self.decision,
            "change_ratio": self.change_ratio,
            "flagged": self.flagged,
            "added_words": self.added_words,
            "removed_words": self.removed_words,
            "original_sha256": self.original_sha256,
            "proposed_sha256": self.proposed_sha256,
            "original_chars": self.original_chars,
            "proposed_chars": self.proposed_chars,
            "original_text": self.original_text,
            "proposed_text": self.proposed_text,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> SuggestionRecord:
        return cls(
            block_index=_int(data.get("block_index")),
            kind=_text(data.get("kind")),
            agent=_text(data.get("agent")),
            reason=_text(data.get("reason")),
            decision=_text(data.get("decision")),
            change_ratio=_float(data.get("change_ratio")),
            flagged=bool(data.get("flagged", False)),
            added_words=_int(data.get("added_words")),
            removed_words=_int(data.get("removed_words")),
            original_sha256=_text(data.get("original_sha256")),
            proposed_sha256=_text(data.get("proposed_sha256")),
            original_chars=_int(data.get("original_chars")),
            proposed_chars=_int(data.get("proposed_chars")),
            original_text=_text(data.get("original_text")),
            proposed_text=_text(data.get("proposed_text")),
        )


@dataclass(frozen=True)
class DecisionCounts:
    """Per-decision suggestion counts for one report."""

    total: int
    accepted: int
    rejected: int
    pending: int
    flagged: int

    def as_dict(self) -> dict[str, int]:
        return {
            "total": self.total,
            "accepted": self.accepted,
            "rejected": self.rejected,
            "pending": self.pending,
            "flagged": self.flagged,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> DecisionCounts:
        return cls(
            total=_int(data.get("total")),
            accepted=_int(data.get("accepted")),
            rejected=_int(data.get("rejected")),
            pending=_int(data.get("pending")),
            flagged=_int(data.get("flagged")),
        )


@dataclass(frozen=True)
class IntegrityCounts:
    """Integrity gate outcomes for one report."""

    errors: int
    warnings: int
    blocked_suggestions: int

    def as_dict(self) -> dict[str, int]:
        return {
            "errors": self.errors,
            "warnings": self.warnings,
            "blocked_suggestions": self.blocked_suggestions,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> IntegrityCounts:
        return cls(
            errors=_int(data.get("errors")),
            warnings=_int(data.get("warnings")),
            blocked_suggestions=_int(data.get("blocked_suggestions")),
        )


@dataclass(frozen=True)
class ComplianceCounts:
    """Guideline checklist outcomes for one report."""

    passed: int
    failed: int
    unverifiable: int

    def as_dict(self) -> dict[str, int]:
        return {
            "passed": self.passed,
            "failed": self.failed,
            "unverifiable": self.unverifiable,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> ComplianceCounts:
        return cls(
            passed=_int(data.get("passed")),
            failed=_int(data.get("failed")),
            unverifiable=_int(data.get("unverifiable")),
        )


@dataclass(frozen=True)
class WordMetrics:
    """Word-count and change-ratio metrics for accepted edits."""

    before: int
    after: int
    delta: int
    mean_change_ratio: float

    def as_dict(self) -> dict[str, object]:
        return {
            "before": self.before,
            "after": self.after,
            "delta": self.delta,
            "mean_change_ratio": self.mean_change_ratio,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> WordMetrics:
        return cls(
            before=_int(data.get("before")),
            after=_int(data.get("after")),
            delta=_int(data.get("delta")),
            mean_change_ratio=_float(data.get("mean_change_ratio")),
        )


@dataclass(frozen=True)
class EditingReport:
    """A complete, serializable record of one editing/review pass."""

    created_at: str
    document: str | None
    mode: str
    agents: tuple[str, ...]
    suggestions: tuple[SuggestionRecord, ...]
    counts: DecisionCounts
    integrity: IntegrityCounts
    compliance: ComplianceCounts | None
    words: WordMetrics
    notes: tuple[str, ...] = ()
    schema: str = REPORT_SCHEMA

    def as_dict(self) -> dict[str, object]:
        return {
            "schema": self.schema,
            "created_at": self.created_at,
            "document": self.document,
            "mode": self.mode,
            "agents": list(self.agents),
            "counts": self.counts.as_dict(),
            "integrity": self.integrity.as_dict(),
            "compliance": self.compliance.as_dict() if self.compliance else None,
            "words": self.words.as_dict(),
            "notes": list(self.notes),
            "suggestions": [suggestion.as_dict() for suggestion in self.suggestions],
        }

    def to_json(self) -> str:
        return json.dumps(self.as_dict(), ensure_ascii=False, indent=2, sort_keys=True)

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> EditingReport:
        compliance_data = data.get("compliance")
        compliance = (
            ComplianceCounts.from_dict(_mapping(compliance_data))
            if isinstance(compliance_data, dict)
            else None
        )
        document = data.get("document")
        return cls(
            created_at=_text(data.get("created_at")),
            document=None if document is None else str(document),
            mode=_text(data.get("mode")),
            agents=tuple(str(agent) for agent in data.get("agents", ())),
            suggestions=tuple(
                SuggestionRecord.from_dict(_mapping(item))
                for item in data.get("suggestions", ())
            ),
            counts=DecisionCounts.from_dict(_mapping(data.get("counts"))),
            integrity=IntegrityCounts.from_dict(_mapping(data.get("integrity"))),
            compliance=compliance,
            words=WordMetrics.from_dict(_mapping(data.get("words"))),
            notes=tuple(str(note) for note in data.get("notes", ())),
            schema=_text(data.get("schema")) or REPORT_SCHEMA,
        )

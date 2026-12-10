"""Build and render language-improvement reports from a review session.

Reports summarize suggestions, decisions, integrity findings, guideline
compliance, and measurable word-level changes. All processing is local.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from manumint.compliance.models import CheckStatus, ComplianceReport
from manumint.core.models import BlockKind, Document
from manumint.reporting.models import (
    ComplianceCounts,
    DecisionCounts,
    EditingReport,
    IntegrityCounts,
    SuggestionRecord,
    WordMetrics,
)
from manumint.review.models import ReviewItem
from manumint.review.session import ReviewSession

if TYPE_CHECKING:
    from manumint.core.session import EditingResult

_WORD_RE = re.compile(r"\b[\w'-]+\b")


def sha256_text(text: str) -> str:
    """Return the SHA-256 hex digest of UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def document_word_count(document: Document) -> int:
    """Count words in prose blocks, excluding tables and reference lists."""
    text = "\n".join(
        block.text
        for block in document.blocks
        if block.kind not in {BlockKind.TABLE, BlockKind.REFERENCE}
    )
    return len(_WORD_RE.findall(text))


def reason_categories(reason: str) -> list[str]:
    """Extract the leading label of each reason clause (e.g. ``Spelling``)."""
    categories: list[str] = []
    for clause in reason.split(";"):
        label = clause.strip().split(":", 1)[0].strip()
        if label:
            categories.append(label)
    return categories


def _record(item: ReviewItem, include_text: bool) -> SuggestionRecord:
    suggestion = item.suggestion
    return SuggestionRecord(
        block_index=suggestion.block_index,
        kind=suggestion.kind.value,
        agent=suggestion.agent,
        reason=suggestion.reason,
        decision=item.decision.value,
        change_ratio=item.rewrite.change_ratio,
        flagged=item.rewrite.flagged,
        added_words=item.rewrite.added_words,
        removed_words=item.rewrite.removed_words,
        original_sha256=sha256_text(suggestion.original),
        proposed_sha256=sha256_text(suggestion.proposed),
        original_chars=len(suggestion.original),
        proposed_chars=len(suggestion.proposed),
        original_text=suggestion.original if include_text else "",
        proposed_text=suggestion.proposed if include_text else "",
    )


def _compliance_counts(report: ComplianceReport) -> ComplianceCounts:
    statuses = Counter(item.status for item in report.items)
    return ComplianceCounts(
        passed=statuses[CheckStatus.PASS],
        failed=statuses[CheckStatus.FAIL],
        unverifiable=statuses[CheckStatus.UNVERIFIABLE],
    )


def build_editing_report(
    session: ReviewSession,
    document: Document,
    editing_result: EditingResult | None = None,
    *,
    include_text: bool = False,
    document_name: str | None = None,
    now: datetime | None = None,
) -> EditingReport:
    """Summarize a review session and the editing pass that produced it."""
    records = tuple(_record(item, include_text) for item in session.items)
    summary = session.summary()

    accepted_document = session.accepted_document()
    before = document_word_count(document)
    after = document_word_count(accepted_document)
    accepted_ratios = [
        item.rewrite.change_ratio for item in session.items if item.accepted
    ]
    mean_ratio = (
        round(sum(accepted_ratios) / len(accepted_ratios), 3) if accepted_ratios else 0.0
    )

    integrity = IntegrityCounts(errors=0, warnings=0, blocked_suggestions=0)
    compliance: ComplianceCounts | None = None
    notes: tuple[str, ...] = ()
    mode = ""
    agents: tuple[str, ...] = ()

    if editing_result is not None:
        integrity = IntegrityCounts(
            errors=len(editing_result.integrity.errors),
            warnings=len(editing_result.integrity.warnings),
            blocked_suggestions=len(editing_result.rejected),
        )
        notes = editing_result.notes
        mode = editing_result.mode.value
        agents = editing_result.agents
        if editing_result.compliance is not None:
            compliance = _compliance_counts(editing_result.compliance)

    return EditingReport(
        created_at=(now or datetime.now(UTC)).isoformat(),
        document=document_name,
        mode=mode,
        agents=agents,
        suggestions=records,
        counts=DecisionCounts(
            total=summary.total,
            accepted=summary.accepted,
            rejected=summary.rejected,
            pending=summary.pending,
            flagged=summary.flagged,
        ),
        integrity=integrity,
        compliance=compliance,
        words=WordMetrics(
            before=before,
            after=after,
            delta=after - before,
            mean_change_ratio=mean_ratio,
        ),
        notes=notes,
    )


def format_editing_report(report: EditingReport) -> str:
    """Render a compact human-readable report."""
    lines = [
        "ManuMint editing report",
        f"Created: {report.created_at}",
        f"Document: {report.document or '(in-memory)'}",
        f"Mode: {report.mode or '(unknown)'}",
        f"Agents: {', '.join(report.agents) if report.agents else '(none)'}",
        (
            f"Suggestions: {report.counts.total} "
            f"(accepted {report.counts.accepted}, rejected {report.counts.rejected}, "
            f"pending {report.counts.pending}, flagged {report.counts.flagged})"
        ),
        (
            f"Words: before {report.words.before}, after {report.words.after} "
            f"(delta {report.words.delta:+d})"
        ),
        f"Mean accepted change: {round(report.words.mean_change_ratio * 100)}%",
        (
            f"Integrity: errors {report.integrity.errors}, "
            f"warnings {report.integrity.warnings}, "
            f"blocked {report.integrity.blocked_suggestions}"
        ),
    ]
    if report.compliance is not None:
        lines.append(
            f"Compliance: pass {report.compliance.passed}, "
            f"fail {report.compliance.failed}, "
            f"unverifiable {report.compliance.unverifiable}"
        )
    by_kind = Counter(record.kind for record in report.suggestions)
    if by_kind:
        lines.append(
            "By kind: " + ", ".join(f"{kind}={count}" for kind, count in sorted(by_kind.items()))
        )
    by_reason = Counter(
        category for record in report.suggestions for category in reason_categories(record.reason)
    )
    if by_reason:
        lines.append(
            "By reason: "
            + ", ".join(f"{name}={count}" for name, count in sorted(by_reason.items()))
        )
    if report.notes:
        lines.append("Notes: " + "; ".join(report.notes))
    details = [
        f"  [{record.decision}] block {record.block_index} | {record.kind} | {record.agent} | "
        f"{record.reason or '(no reason)'}"
        for record in report.suggestions
    ]
    if details:
        lines.append("Suggestion log:")
        lines.extend(details)
    return "\n".join(lines)

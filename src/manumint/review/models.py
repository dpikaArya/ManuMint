"""Models for author review, decisions, and rewrite warnings."""

from __future__ import annotations

from dataclasses import dataclass

from manumint.core.models import ReviewDecision, Suggestion


@dataclass(frozen=True)
class RewriteFlag:
    """A minimal-intervention warning attached to a suggestion."""

    code: str
    message: str


@dataclass(frozen=True)
class RewriteAssessment:
    """Heuristic assessment of how much a suggestion rewrites a block."""

    change_ratio: float
    added_words: int
    removed_words: int
    flags: tuple[RewriteFlag, ...] = ()

    @property
    def flagged(self) -> bool:
        return bool(self.flags)


@dataclass(frozen=True)
class ReviewItem:
    """One suggestion plus the author's decision and rewrite assessment."""

    suggestion: Suggestion
    decision: ReviewDecision = ReviewDecision.PENDING
    rewrite: RewriteAssessment = RewriteAssessment(0.0, 0, 0)

    @property
    def accepted(self) -> bool:
        return self.decision is ReviewDecision.ACCEPTED

    @property
    def rejected(self) -> bool:
        return self.decision is ReviewDecision.REJECTED

    @property
    def pending(self) -> bool:
        return self.decision is ReviewDecision.PENDING


@dataclass(frozen=True)
class ReviewSummary:
    """Counts for a review session."""

    total: int
    accepted: int
    rejected: int
    pending: int
    flagged: int

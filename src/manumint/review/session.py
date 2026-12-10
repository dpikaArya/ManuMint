"""Human-in-the-loop review with per-suggestion accept/reject decisions."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import replace
from pathlib import Path

from manumint.core.models import Document, ReviewDecision, Suggestion
from manumint.io.docx import DocxManuscript
from manumint.review.models import ReviewItem, ReviewSummary, RewriteAssessment
from manumint.review.validator import assess_suggestion
from manumint.utils.compare import format_before_after


class ReviewError(ValueError):
    """Raised when a review decision or accepted edit cannot be applied."""


def _clone_document(document: Document) -> Document:
    return Document(
        blocks=[replace(block, meta=dict(block.meta)) for block in document.blocks],
        source_path=document.source_path,
        backup_path=document.backup_path,
    )


class ReviewSession:
    """Track decisions for suggestions without mutating the original document.

    Decisions are immutable: every ``accept``/``reject`` call returns a new
    session with one changed item. ``accepted_document`` builds a fresh copy
    containing only the accepted suggestions.
    """

    def __init__(
        self,
        document: Document,
        suggestions: Sequence[Suggestion],
    ) -> None:
        self._document = _clone_document(document)
        self._items = tuple(
            ReviewItem(
                suggestion=suggestion,
                decision=ReviewDecision.PENDING,
                rewrite=assess_suggestion(suggestion),
            )
            for suggestion in suggestions
        )
        indices = [item.suggestion.block_index for item in self._items]
        if len(indices) != len(set(indices)):
            raise ReviewError("Review currently supports one suggestion per block.")

    @classmethod
    def _from_items(cls, document: Document, items: tuple[ReviewItem, ...]) -> ReviewSession:
        session = cls.__new__(cls)
        session._document = document
        session._items = items
        return session

    @property
    def document(self) -> Document:
        """A defensive copy of the original document."""
        return _clone_document(self._document)

    @property
    def items(self) -> tuple[ReviewItem, ...]:
        return self._items

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[ReviewItem]:
        return iter(self._items)

    def _check_index(self, index: int) -> None:
        if not 0 <= index < len(self._items):
            raise ReviewError(f"Review index out of range: {index}")

    def decide(self, index: int, decision: ReviewDecision) -> ReviewSession:
        """Return a new session with one item's decision changed."""
        self._check_index(index)
        items = list(self._items)
        items[index] = replace(items[index], decision=decision)
        return ReviewSession._from_items(self._document, tuple(items))

    def accept(self, index: int) -> ReviewSession:
        return self.decide(index, ReviewDecision.ACCEPTED)

    def reject(self, index: int) -> ReviewSession:
        return self.decide(index, ReviewDecision.REJECTED)

    def decide_all(
        self,
        decision: ReviewDecision,
        *,
        only_pending: bool = False,
    ) -> ReviewSession:
        items = tuple(
            replace(item, decision=decision)
            if not only_pending or item.pending
            else item
            for item in self._items
        )
        return ReviewSession._from_items(self._document, items)

    def accept_all(self) -> ReviewSession:
        return self.decide_all(ReviewDecision.ACCEPTED)

    def reject_all(self) -> ReviewSession:
        return self.decide_all(ReviewDecision.REJECTED)

    def summary(self) -> ReviewSummary:
        return ReviewSummary(
            total=len(self._items),
            accepted=sum(item.accepted for item in self._items),
            rejected=sum(item.rejected for item in self._items),
            pending=sum(item.pending for item in self._items),
            flagged=sum(item.rewrite.flagged for item in self._items),
        )

    def render(self, index: int) -> str:
        """Render one review item with a before/after word-level diff."""
        self._check_index(index)
        item = self._items[index]
        suggestion = item.suggestion
        lines = [
            f"[{index + 1}] Block {suggestion.block_index} | {suggestion.kind.value} | "
            f"{suggestion.agent}",
            f"Reason: {suggestion.reason or '(none)'}",
            format_before_after(suggestion.original, suggestion.proposed),
            f"Rewrite: {_format_assessment(item.rewrite)}",
        ]
        return "\n".join(lines)

    def render_all(self) -> str:
        return "\n\n".join(self.render(index) for index in range(len(self._items)))

    def accepted_document(self) -> Document:
        """Build a fresh document containing only accepted suggestions."""
        result = _clone_document(self._document)
        positions = {block.index: position for position, block in enumerate(result.blocks)}
        for item in self._items:
            if not item.accepted:
                continue
            suggestion = item.suggestion
            position = positions.get(suggestion.block_index)
            if position is None:
                raise ReviewError(f"Unknown block index: {suggestion.block_index}")
            block = result.blocks[position]
            if block.text == suggestion.proposed:
                continue
            if block.text != suggestion.original:
                raise ReviewError(
                    f"Suggestion for block {suggestion.block_index} no longer applies."
                )
            block.text = suggestion.proposed
        return result


def _format_assessment(assessment: RewriteAssessment) -> str:
    if not assessment.flags:
        return f"minimal ({round(assessment.change_ratio * 100)}% word change)"
    return "; ".join(flag.message for flag in assessment.flags)


def export_accepted(
    session: ReviewSession,
    manuscript: DocxManuscript,
    destination: str | Path,
    *,
    overwrite: bool = False,
) -> Path:
    """Export accepted suggestions while leaving the source manuscript untouched."""
    return manuscript.export(
        destination,
        session.accepted_document(),
        overwrite=overwrite,
    )

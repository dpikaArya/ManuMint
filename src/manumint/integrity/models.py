"""Integrity and consistency issue models."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Severity(StrEnum):
    """How strongly an integrity issue affects export/review."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class IssueCode(StrEnum):
    """Stable identifiers for integrity and consistency findings."""

    NUMERIC_CHANGED = "numeric_changed"
    UNIT_CHANGED = "unit_changed"
    STAT_CHANGED = "stat_changed"
    CITATION_CHANGED = "citation_changed"
    NEGATION_CHANGED = "negation_changed"
    DIRECTION_CHANGED = "direction_changed"
    MODALITY_CHANGED = "modality_changed"
    QUANTITY_CHANGED = "quantity_changed"
    CAUSAL_CHANGED = "causal_changed"
    SIGNIFICANCE_CHANGED = "significance_changed"
    ABBREVIATION_CONFLICT = "abbreviation_conflict"
    ABBREVIATION_BEFORE_DEFINITION = "abbreviation_before_definition"
    ABBREVIATION_UNUSED = "abbreviation_unused"
    TERM_VARIANT = "term_variant"
    MISSING_FIGURE_OR_TABLE = "missing_figure_or_table"
    DUPLICATE_FIGURE_OR_TABLE = "duplicate_figure_or_table"
    UNREFERENCED_FIGURE_OR_TABLE = "unreferenced_figure_or_table"


@dataclass(frozen=True)
class IntegrityIssue:
    """A single integrity or consistency finding."""

    code: IssueCode
    message: str
    severity: Severity
    block_index: int | None = None
    original: str = ""
    proposed: str = ""

    @property
    def blocking(self) -> bool:
        """Errors block a suggestion or export; warnings/info are advisory."""
        return self.severity is Severity.ERROR


@dataclass(frozen=True)
class IntegrityReport:
    """A collection of integrity findings, possibly empty."""

    issues: tuple[IntegrityIssue, ...] = ()

    @property
    def errors(self) -> tuple[IntegrityIssue, ...]:
        return tuple(issue for issue in self.issues if issue.severity is Severity.ERROR)

    @property
    def warnings(self) -> tuple[IntegrityIssue, ...]:
        return tuple(issue for issue in self.issues if issue.severity is Severity.WARNING)

    @property
    def blocking(self) -> bool:
        return any(issue.blocking for issue in self.issues)

    @property
    def ok(self) -> bool:
        return not self.blocking

    def for_block(self, block_index: int) -> tuple[IntegrityIssue, ...]:
        return tuple(issue for issue in self.issues if issue.block_index == block_index)

    def merge(self, other: IntegrityReport) -> IntegrityReport:
        return IntegrityReport(self.issues + other.issues)

    def deduplicated(self) -> IntegrityReport:
        return IntegrityReport(tuple(dict.fromkeys(self.issues)))

"""Local editing reports and an append-only audit history."""

from manumint.reporting.audit import AuditError, AuditLog
from manumint.reporting.models import (
    REPORT_SCHEMA,
    ComplianceCounts,
    DecisionCounts,
    EditingReport,
    IntegrityCounts,
    SuggestionRecord,
    WordMetrics,
)
from manumint.reporting.report import (
    build_editing_report,
    document_word_count,
    format_editing_report,
    reason_categories,
    sha256_text,
)

__all__ = [
    "REPORT_SCHEMA",
    "AuditError",
    "AuditLog",
    "ComplianceCounts",
    "DecisionCounts",
    "EditingReport",
    "IntegrityCounts",
    "SuggestionRecord",
    "WordMetrics",
    "build_editing_report",
    "document_word_count",
    "format_editing_report",
    "reason_categories",
    "sha256_text",
]

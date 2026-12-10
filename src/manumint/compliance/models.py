"""Models for guideline-derived compliance requirements and checklists."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class RequirementCategory(StrEnum):
    """Recognized guideline requirement categories."""

    ABSTRACT = "abstract"
    HEADINGS = "headings"
    KEYWORDS = "keywords"
    SPELLING = "spelling"
    REFERENCES = "references"
    WORD_LIMIT = "word_limit"
    UNKNOWN = "unknown"


class CheckStatus(StrEnum):
    """Outcome of checking one guideline requirement."""

    PASS = "pass"
    FAIL = "fail"
    UNVERIFIABLE = "unverifiable"


@dataclass(frozen=True)
class Requirement:
    """One requirement extracted only from user-provided guidelines."""

    category: RequirementCategory
    text: str
    source: str = ""
    recognized: bool = True
    details: dict[str, object] = field(default_factory=dict)

    def get(self, key: str, default: object = None) -> object:
        return self.details.get(key, default)


@dataclass(frozen=True)
class ChecklistItem:
    """A checklist row tying a requirement to its current document status."""

    requirement: Requirement
    status: CheckStatus
    detail: str = ""
    block_index: int | None = None

    @property
    def ok(self) -> bool:
        return self.status is CheckStatus.PASS


@dataclass(frozen=True)
class ComplianceReport:
    """Checklist generated strictly from the supplied guidelines."""

    items: tuple[ChecklistItem, ...] = ()
    source: str | None = None

    @property
    def failures(self) -> tuple[ChecklistItem, ...]:
        return tuple(item for item in self.items if item.status is CheckStatus.FAIL)

    @property
    def unverifiable(self) -> tuple[ChecklistItem, ...]:
        return tuple(
            item for item in self.items if item.status is CheckStatus.UNVERIFIABLE
        )

    @property
    def ok(self) -> bool:
        return not self.failures

    @property
    def needs_attention(self) -> bool:
        return bool(self.failures or self.unverifiable)

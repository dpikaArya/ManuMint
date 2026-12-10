"""Journal compliance agent derived only from user-provided guidelines."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from manumint.compliance.checklist import build_checklist
from manumint.compliance.models import ComplianceReport, Requirement
from manumint.compliance.parser import parse_guideline_file, parse_guidelines
from manumint.core.models import Document, Suggestion


class ComplianceAgent:
    """Check a manuscript against explicitly supplied journal requirements.

    The agent never rewrites text and never invents rules. It returns a
    checklist whose rows are traceable to the supplied guideline statements.
    """

    name = "compliance"

    def __init__(self, requirements: Sequence[Requirement], source: str | None = None) -> None:
        self.requirements = tuple(requirements)
        self.source = source

    @classmethod
    def from_guideline_file(cls, path: str | Path) -> ComplianceAgent:
        """Build the agent from a local guideline file."""
        source = str(Path(path))
        return cls(parse_guideline_file(path), source=source)

    @classmethod
    def from_text(cls, text: str, source: str = "<guidelines>") -> ComplianceAgent:
        """Build the agent from guideline text."""
        return cls(parse_guidelines(text, source=source), source=source)

    def check(self, document: Document) -> ComplianceReport:
        """Evaluate the checklist against ``document``."""
        return build_checklist(document, self.requirements, source=self.source)

    def propose(self, document: Document) -> tuple[Suggestion, ...]:
        """Compliance is reported, not silently applied; no revision suggestions."""
        del document
        return ()

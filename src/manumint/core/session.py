"""Editing modes and lightweight agent orchestration.

Composes the local text agents for the selected editing mode and returns
reviewable suggestions. Integrity checks gate edits that would alter numbers,
units, statistics, or citations. The source document is never mutated.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from manumint.agents.base import BaseTextAgent
from manumint.agents.compliance import ComplianceAgent
from manumint.agents.journal import JournalLanguageAgent, JournalProfile
from manumint.agents.local_model import LocalModelAgent
from manumint.agents.polishing import PolishingAgent
from manumint.agents.proofreading import ProofreadingAgent
from manumint.compliance.models import ComplianceReport
from manumint.core.config import EditingMode, ManuMintConfig
from manumint.core.models import Document, Suggestion, SuggestionKind
from manumint.inference.runtime import LocalRuntime, build_local_runtime
from manumint.integrity.checks import IntegrityChecker
from manumint.integrity.models import IntegrityIssue, IntegrityReport


@dataclass(frozen=True)
class EditingResult:
    """Suggestions produced for a document in a given editing mode."""

    mode: EditingMode
    agents: tuple[str, ...]
    suggestions: tuple[Suggestion, ...]
    integrity: IntegrityReport = field(default_factory=IntegrityReport)
    rejected: tuple[IntegrityIssue, ...] = ()
    notes: tuple[str, ...] = ()
    compliance: ComplianceReport | None = None


def _combine_kind(kinds: list[SuggestionKind]) -> SuggestionKind:
    if SuggestionKind.COMPLIANCE in kinds:
        return SuggestionKind.COMPLIANCE
    if SuggestionKind.CLARITY in kinds or SuggestionKind.CONCISION in kinds:
        return SuggestionKind.CLARITY
    return SuggestionKind.GRAMMAR


class EditingSession:
    """Run the agents for a selected editing mode over a document."""

    def __init__(
        self,
        config: ManuMintConfig | None = None,
        journal_profile: JournalProfile | None = None,
        *,
        local_runtime: LocalRuntime | None = None,
        integrity_checker: IntegrityChecker | None = None,
        compliance_agent: ComplianceAgent | None = None,
    ) -> None:
        self.config = config if config is not None else ManuMintConfig()
        mode = self.config.editing_mode
        notes: list[str] = []

        agents: list[BaseTextAgent] = [ProofreadingAgent()]
        if mode in {EditingMode.ACADEMIC_POLISHING, EditingMode.JOURNAL_SPECIFIC}:
            agents.append(PolishingAgent())

        runtime = local_runtime
        if runtime is None and self.config.use_local_model:
            runtime = build_local_runtime(self.config.model)
        if runtime is not None:
            local_agent = LocalModelAgent(runtime)
            if local_agent.available:
                agents.append(local_agent)
                notes.append(f"Local model enabled: {local_agent.label}")
            else:
                notes.append(f"Local model skipped (unavailable): {local_agent.label}")
        elif self.config.use_local_model:
            notes.append("Local model skipped: no local runtime configured")

        if mode is EditingMode.JOURNAL_SPECIFIC:
            if journal_profile is None:
                raise ValueError(
                    "Journal-specific mode requires a JournalProfile "
                    "with user-supplied preferences."
                )
            agents.append(JournalLanguageAgent(journal_profile))

        self.agents: tuple[BaseTextAgent, ...] = tuple(agents)
        self.notes: tuple[str, ...] = tuple(notes)
        self.checker = integrity_checker if integrity_checker is not None else IntegrityChecker()
        self.compliance_agent = compliance_agent

    @property
    def agent_names(self) -> tuple[str, ...]:
        return tuple(agent.name for agent in self.agents)

    def propose(self, document: Document) -> EditingResult:
        suggestions: list[Suggestion] = []
        integrity_issues: list[IntegrityIssue] = []
        rejected: list[IntegrityIssue] = []

        for block in document.blocks:
            applicable = [agent for agent in self.agents if block.kind in agent.block_kinds]
            if not applicable:
                continue

            text = block.text
            reasons: list[str] = []
            kinds: list[SuggestionKind] = []
            changed_by: list[str] = []

            for agent in applicable:
                result = agent.review(text, block)
                if result.text == text:
                    continue
                text = result.text
                reasons.extend(result.reasons)
                kinds.append(result.kind)
                changed_by.append(agent.name)

            if text == block.text:
                continue

            report = self.checker.check_change(block.text, text, block.index)
            integrity_issues.extend(report.issues)
            if report.blocking:
                rejected.extend(report.errors)
                continue

            suggestions.append(
                Suggestion(
                    block_index=block.index,
                    kind=_combine_kind(kinds),
                    original=block.text,
                    proposed=text,
                    reason="; ".join(dict.fromkeys(reasons)),
                    agent="+".join(changed_by),
                )
            )

        integrity_issues.extend(self.checker.check_document(document).issues)
        integrity = IntegrityReport(tuple(dict.fromkeys(integrity_issues)))

        return EditingResult(
            mode=self.config.editing_mode,
            agents=self.agent_names,
            suggestions=tuple(suggestions),
            integrity=integrity,
            rejected=tuple(dict.fromkeys(rejected)),
            notes=self.notes,
            compliance=(
                self.compliance_agent.check(document)
                if self.compliance_agent is not None
                else None
            ),
        )

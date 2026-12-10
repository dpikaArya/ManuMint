"""Editing and integrity agents."""

from manumint.agents.base import BaseTextAgent, ReviewResult, TextEditingAgent, match_case
from manumint.agents.compliance import ComplianceAgent
from manumint.agents.journal import JournalLanguageAgent, JournalProfile
from manumint.agents.local_model import LocalModelAgent
from manumint.agents.polishing import PolishingAgent
from manumint.agents.proofreading import ProofreadingAgent

__all__ = [
    "BaseTextAgent",
    "ComplianceAgent",
    "JournalLanguageAgent",
    "JournalProfile",
    "LocalModelAgent",
    "PolishingAgent",
    "ProofreadingAgent",
    "ReviewResult",
    "TextEditingAgent",
    "match_case",
]

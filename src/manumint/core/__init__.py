"""Core configuration, models, agents, and orchestration."""

from __future__ import annotations

from manumint.core.config import EditingMode, ManuMintConfig, ModelConfig, PrivacyConfig
from manumint.core.models import (
    Agent,
    Block,
    BlockKind,
    Document,
    ReviewDecision,
    Suggestion,
    SuggestionKind,
)

__all__ = [
    "Agent",
    "Block",
    "BlockKind",
    "Document",
    "EditingMode",
    "EditingResult",
    "EditingSession",
    "ManuMintConfig",
    "ModelConfig",
    "PrivacyConfig",
    "ReviewDecision",
    "Suggestion",
    "SuggestionKind",
]


def __getattr__(name: str) -> object:
    """Lazily expose orchestration to avoid an import cycle with agent modules."""
    if name in {"EditingResult", "EditingSession"}:
        from manumint.core.session import EditingResult, EditingSession

        return {"EditingResult": EditingResult, "EditingSession": EditingSession}[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

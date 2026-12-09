"""Application configuration and the editing-mode contract."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class EditingMode(StrEnum):
    """The three supported editing modes."""

    PROOFREADING = "proofreading"
    ACADEMIC_POLISHING = "academic_polishing"
    JOURNAL_SPECIFIC = "journal_specific"


@dataclass(frozen=True)
class PrivacyConfig:
    """Guarantees that manuscript processing stays local.

    ``allow_network`` must never be enabled for manuscript content. It exists
    so the privacy guard is explicit and testable rather than implicit.
    """

    allow_network: bool = False
    require_local_runtime: bool = True

    def __post_init__(self) -> None:
        if self.allow_network:
            raise ValueError("Network access is forbidden for manuscript processing.")


@dataclass(frozen=True)
class ModelConfig:
    """Local inference configuration.

    ``runtime`` is a local runtime identifier (``ollama`` or ``command`` for a
    llama.cpp-style executable). ``host`` must be a loopback address. No API
    keys or remote endpoints are permitted.
    """

    runtime: str | None = None
    model_name: str | None = None
    host: str = "http://127.0.0.1:11434"
    command: tuple[str, ...] = ()
    timeout_s: float = 120.0

    def __post_init__(self) -> None:
        for value in (self.runtime, self.model_name):
            if value and ("://" in value or "api_key" in value.lower()):
                raise ValueError("ModelConfig must describe a local runtime/model.")
        command = tuple(str(part) for part in self.command)
        object.__setattr__(self, "command", command)
        if self.timeout_s <= 0:
            raise ValueError("timeout_s must be positive.")


@dataclass(frozen=True)
class ManuMintConfig:
    """Top-level application configuration."""

    editing_mode: EditingMode = EditingMode.PROOFREADING
    privacy: PrivacyConfig = field(default_factory=PrivacyConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    minimal_intervention: bool = True
    use_local_model: bool = False

"""Guard tests for the free/local-only constraints."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
REQUIREMENTS = [
    PROJECT_ROOT / "requirements.txt",
    PROJECT_ROOT / "requirements-dev.txt",
    PROJECT_ROOT / "pyproject.toml",
]

FORBIDDEN_HINTS = (
    "openai",
    "anthropic",
    "api_key",
    "requests",
    "httpx",
    "boto3",
    "azure",
)


def test_requirements_avoid_paid_or_network_sdks() -> None:
    for path in REQUIREMENTS:
        text = path.read_text(encoding="utf-8").lower()
        for hint in FORBIDDEN_HINTS:
            assert hint not in text, f"{hint!r} found in {path.name}"


def test_source_has_no_network_sdk_imports() -> None:
    for module in SRC.rglob("*.py"):
        text = module.read_text(encoding="utf-8")
        for hint in ("import requests", "import httpx", "from openai", "from anthropic"):
            assert hint not in text, f"{hint!r} found in {module}"

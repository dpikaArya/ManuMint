"""Numeric and scientific-token preservation helpers."""

from __future__ import annotations

import re

_NUMBER_RE = re.compile(r"\d[\d,.]*%?")
_CITATION_RE = re.compile(r"\[\s*\d+(?:\s*[-,]\s*\d+)*\s*\]")


def numeric_tokens(text: str) -> tuple[str, ...]:
    """Return numeric tokens in order (e.g. ``42``, ``12.5``, ``95%``)."""
    return tuple(_NUMBER_RE.findall(text))


def citation_tokens(text: str) -> tuple[str, ...]:
    """Return bracketed numeric citations in order (e.g. ``[1]``, ``[2-4]``)."""
    return tuple(_CITATION_RE.findall(text))


def numbers_preserved(before: str, after: str) -> bool:
    """Return True when numeric tokens are unchanged, including their order."""
    return numeric_tokens(before) == numeric_tokens(after)


def citations_preserved(before: str, after: str) -> bool:
    """Return True when bracketed numeric citations are unchanged."""
    return citation_tokens(before) == citation_tokens(after)

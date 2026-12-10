"""Presentation-safe formatting helpers for the local web interface.

Pure functions only: no Streamlit, no manuscript processing. Everything is
HTML-escaped before markup is added, so manuscript text cannot inject markup.
"""

from __future__ import annotations

import difflib
import html
import re

_TOKEN_RE = re.compile(r"\S+\s*")


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text)


def marked_sides(original: str, proposed: str) -> tuple[str, str]:
    """Return escaped HTML for the original and corrected sides of a diff."""
    old_tokens = _tokens(original)
    new_tokens = _tokens(proposed)
    matcher = difflib.SequenceMatcher(a=old_tokens, b=new_tokens, autojunk=False)

    old_parts: list[str] = []
    new_parts: list[str] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        old_text = html.escape("".join(old_tokens[i1:i2]))
        new_text = html.escape("".join(new_tokens[j1:j2]))
        if tag == "equal":
            old_parts.append(old_text)
            new_parts.append(new_text)
        elif tag == "delete":
            old_parts.append(_mark(old_text, "mm-del"))
        elif tag == "insert":
            new_parts.append(_mark(new_text, "mm-ins"))
        else:
            old_parts.append(_mark(old_text, "mm-del"))
            new_parts.append(_mark(new_text, "mm-ins"))
    return "".join(old_parts), "".join(new_parts)


def _mark(text: str, css_class: str) -> str:
    core = text.rstrip()
    if not core:
        return text
    trailing = text[len(core) :]
    return f'<mark class="{css_class}">{core}</mark>{trailing}'


def status_badge(decision: str) -> str:
    """Return a short, user-facing label for a review decision."""
    return {
        "accepted": "Accepted",
        "rejected": "Rejected",
        "pending": "Pending",
    }.get(decision, decision.title())


def human_bytes(size: int) -> str:
    """Format a byte count for the local storage panel."""
    value = float(max(size, 0))
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def short(text: str, limit: int = 90) -> str:
    """Truncate a display string without breaking on whitespace."""
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 1].rstrip() + "\u2026"

"""Before/after text comparison helpers for reviewable suggestions."""

from __future__ import annotations

import difflib
import re

_TOKEN_RE = re.compile(r"\S+\s*")


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text)


def _render_marked(tokens: list[str], opener: str, closer: str) -> str:
    raw = "".join(tokens)
    core = raw.rstrip()
    if not core:
        return raw
    trailing = raw[len(core) :]
    return f"{opener}{core}{closer}{trailing}"


def format_inline_diff(original: str, proposed: str) -> str:
    """Render a word-level diff with ``[-deleted-]`` and ``{+added+}`` markers."""
    old_tokens = _tokens(original)
    new_tokens = _tokens(proposed)
    matcher = difflib.SequenceMatcher(a=old_tokens, b=new_tokens, autojunk=False)

    parts: list[str] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            parts.append("".join(old_tokens[i1:i2]))
            continue
        if i1 < i2:
            parts.append(_render_marked(old_tokens[i1:i2], "[-", "-]"))
        if j1 < j2:
            parts.append(_render_marked(new_tokens[j1:j2], "{+", "+}"))
    return "".join(parts)


def format_before_after(original: str, proposed: str) -> str:
    """Produce a compact before/after/diff view of one suggestion."""
    return "\n".join(
        [
            f"Before: {original}",
            f"After:  {proposed}",
            f"Diff:   {format_inline_diff(original, proposed)}",
        ]
    )

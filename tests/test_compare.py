"""Tests for before/after comparison helpers."""

from __future__ import annotations

from manumint.utils.compare import format_before_after, format_inline_diff


def test_equal_text_has_no_markers() -> None:
    text = "Soil carbon varied with depth."
    merged = format_inline_diff(text, text)
    assert merged == text
    assert "[-" not in merged
    assert "{+" not in merged


def test_inline_diff_marks_deletions_and_additions() -> None:
    merged = format_inline_diff("Teh data were analyzed.", "The data were analyzed.")
    assert "[-Teh-]" in merged
    assert "{+The+}" in merged


def test_before_after_view_has_all_sections() -> None:
    rendered = format_before_after("teh data", "The data")
    assert rendered.startswith("Before: teh data")
    assert "After:  The data" in rendered
    assert "Diff:" in rendered

"""Tests for numeric, unit, statistic, and citation preservation helpers."""

from __future__ import annotations

from manumint.utils.validate import (
    citation_tokens,
    citations_preserved,
    numbers_preserved,
    numeric_tokens,
    stats_preserved,
    stats_tokens,
    unit_tokens,
    units_preserved,
)


def test_numeric_tokens_preserve_order_and_percentages() -> None:
    assert numeric_tokens("We used 42 samples at 95% confidence.") == ("42", "95%")
    assert numbers_preserved("42 samples, 95% CI", "95% CI, 42 samples") is False


def test_unit_tokens_detect_measurements() -> None:
    assert unit_tokens("We used 12.5 mg and incubated at 37 °C for 5 days.") == (
        "12.5 mg",
        "37 °C",
        "5 days",
    )


def test_units_preserved_rejects_unit_changes() -> None:
    assert units_preserved("We added 10 mg NaCl.", "We added 10 mg NaCl.") is True
    assert units_preserved("We added 10 mg NaCl.", "We added 10 g NaCl.") is False


def test_stat_tokens_detect_p_values_and_sample_sizes() -> None:
    assert stats_tokens("The effect was significant (p < 0.05, n = 42).") == (
        "p < 0.05",
        "n = 42",
    )
    assert stats_preserved("p < 0.05", "p > 0.05") is False


def test_citation_tokens_cover_numeric_and_author_year_styles() -> None:
    text = "Prior work [1] and (Smith et al., 2020) plus Lee et al. (2019)."
    assert citation_tokens(text) == (
        "[1]",
        "(Smith et al., 2020)",
        "Lee et al. (2019)",
    )


def test_author_year_citation_changes_are_detected() -> None:
    assert citations_preserved("(Smith et al., 2020)", "(Smith et al., 2021)") is False

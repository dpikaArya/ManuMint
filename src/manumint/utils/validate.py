"""Numeric, unit, statistic, and citation preservation helpers."""

from __future__ import annotations

import re

_NUMBER_RE = re.compile(r"\d[\d,.]*%?")

# Longest alternatives first so ``mg`` is preferred over ``m`` and ``mL`` over ``m``.
_UNIT_ALTERNATIVES = (
    "cells/mL",
    "CFU/mL",
    "mg/kg",
    "µg/kg",
    "μg/kg",
    "mg/L",
    "µg/L",
    "μg/L",
    "g/L",
    "km2",
    "cm2",
    "mm2",
    "m2",
    "km3",
    "cm3",
    "mm3",
    "m3",
    "kDa",
    "MPa",
    "kPa",
    "mSv",
    "µSv",
    "μSv",
    "mGy",
    "kBq",
    "mmHg",
    "kcal",
    "kJ",
    "kg",
    "mg",
    "µg",
    "μg",
    "ug",
    "ng",
    "pg",
    "km",
    "cm",
    "mm",
    "µm",
    "μm",
    "um",
    "nm",
    "mL",
    "ml",
    "µL",
    "μL",
    "uL",
    "dL",
    "dl",
    "mol",
    "mmol",
    "µmol",
    "μmol",
    "umol",
    "nmol",
    "mM",
    "µM",
    "μM",
    "uM",
    "nM",
    "pM",
    "°C",
    "℃",
    "ms",
    "µs",
    "μs",
    "us",
    "ns",
    "min",
    "hrs",
    "hr",
    "day",
    "days",
    "week",
    "weeks",
    "month",
    "months",
    "year",
    "years",
    "ppm",
    "ppb",
    "rpm",
    "SD",
    "SE",
    "CI",
    "IQR",
    "IU",
    "Gy",
    "Sv",
    "Bq",
    "%",
    "‰",
    "ha",
    "Da",
    "kJ",
    "kg",
    "L",
    "l",
    "M",
    "K",
    "g",
    "s",
    "h",
    "d",
    "U",
)
_UNIT_PATTERN = "|".join(
    re.escape(unit) for unit in sorted(set(_UNIT_ALTERNATIVES), key=len, reverse=True)
)

_MEASUREMENT_RE = re.compile(
    r"(?<![\w.])"
    r"\d[\d,]*(?:\.\d+)?"
    r"(?:\s*(?:±|\+/-|\+-)\s*\d[\d,]*(?:\.\d+)?)?"
    rf"\s*(?:{_UNIT_PATTERN})"
    r"(?!\w)"
)

_STAT_RE = re.compile(
    r"\b(?:p|P)\s*[=<>≤≥]\s*[-\d.]+"
    r"|\b(?:n|N|r|R|R2|R²|OR|HR|RR|df|F|t)\s*=\s*[-\d.]+"
    r"|\b\d+(?:\.\d+)?%\s*(?:CI|confidence interval)\b"
)

_CITATION_ANY_RE = re.compile(
    r"\[\s*\d+(?:\s*[-,]\s*\d+)*\s*\]"
    r"|\b[A-Z][A-Za-z'’-]+(?:\s+et\s+al\.)?"
    r"(?:\s+(?:and|&)\s+[A-Z][A-Za-z'’-]+)?\s+\((?:19|20)\d{2}[a-z]?\)"
    r"|\([^()]*(?:19|20)\d{2}[a-z]?[^()]*\)"
)


def _normalize(token: str) -> str:
    return " ".join(token.split())


def numeric_tokens(text: str) -> tuple[str, ...]:
    """Return numeric tokens in order (e.g. ``42``, ``12.5``, ``95%``)."""
    return tuple(_NUMBER_RE.findall(text))


def unit_tokens(text: str) -> tuple[str, ...]:
    """Return measured quantities with their units (e.g. ``12.5 mg``, ``37 °C``)."""
    return tuple(_normalize(match.group(0)) for match in _MEASUREMENT_RE.finditer(text))


def stats_tokens(text: str) -> tuple[str, ...]:
    """Return statistical expressions such as ``p < 0.05`` and ``n = 42``."""
    return tuple(_normalize(match.group(0)) for match in _STAT_RE.finditer(text))


def citation_tokens(text: str) -> tuple[str, ...]:
    """Return bracketed, parenthetical, and narrative citation tokens in order."""
    return tuple(_normalize(match.group(0)) for match in _CITATION_ANY_RE.finditer(text))


def numbers_preserved(before: str, after: str) -> bool:
    """Return True when numeric tokens are unchanged, including their order."""
    return numeric_tokens(before) == numeric_tokens(after)


def units_preserved(before: str, after: str) -> bool:
    """Return True when measured quantities and units are unchanged."""
    return unit_tokens(before) == unit_tokens(after)


def stats_preserved(before: str, after: str) -> bool:
    """Return True when statistical expressions are unchanged."""
    return stats_tokens(before) == stats_tokens(after)


def citations_preserved(before: str, after: str) -> bool:
    """Return True when bracketed and author-year citations are unchanged."""
    return citation_tokens(before) == citation_tokens(after)

"""Conservative guideline ingestion and requirement extraction.

Only statements that can be tied to an explicit guideline cue are turned into
requirements. Statements that look like requirements but cannot be classified
are retained as UNKNOWN so the author can review them; the application never
invents a journal rule.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

from manumint.compliance.models import Requirement, RequirementCategory
from manumint.io.docx import DocumentIngestError, ingest_docx

_TEXT_SUFFIXES = {".txt", ".md", ".markdown"}


class GuidelineError(ValueError):
    """Raised when a guideline document cannot be read or interpreted."""


_SECTION_NAMES = (
    "Author Contributions",
    "Conflict of Interest",
    "Data Availability",
    "Materials and Methods",
    "Supplementary Material",
    "Acknowledgements",
    "Acknowledgments",
    "Abstract",
    "Introduction",
    "Methods",
    "Methodology",
    "Results",
    "Discussion",
    "Conclusions",
    "Conclusion",
    "References",
    "Funding",
)
_SECTION_BY_LOWER = {name.lower(): name for name in _SECTION_NAMES}
_SECTION_RE = re.compile(
    r"\b("
    + "|".join(re.escape(name) for name in sorted(_SECTION_NAMES, key=len, reverse=True))
    + r")\b",
    re.IGNORECASE,
)

_REQUIREMENT_CUE_RE = re.compile(
    r"\b(?:must|should|shall|required?|requires?|mandatory|include[sd]?|contain[sd]?|"
    r"provide[sd]?|use[sd]?|limit(?:ed|s)?|maximum|minimum|max|min|no more than|"
    r"not exceed|at least|at most|word count|headings?|sections?|abstract|keywords?|"
    r"references?|citations?|spelling|english|format|style)\b",
    re.IGNORECASE,
)
_OPTIONAL_RE = re.compile(
    r"\b(?:not required|optional|not necessary|not needed)\b", re.IGNORECASE
)
_LIMIT_RE = re.compile(
    r"(?:not exceed|no more than|maximum(?: of)?|limit(?:ed)? to|up to|at most|"
    r"max(?:imum)?(?: of)?)\s*(?:of\s*)?(\d{1,5})\s*words?",
    re.IGNORECASE,
)
_MIN_WORDS_RE = re.compile(
    r"(?:at least|minimum(?: of)?|no fewer than|not less than)\s*"
    r"(?:of\s*)?(\d{1,5})\s*words?",
    re.IGNORECASE,
)
_KEYWORD_RANGE_RE = re.compile(
    r"(\d{1,2})\s*(?:-|\u2013|to|or)\s*(\d{1,2})\s*keywords?", re.IGNORECASE
)
_KEYWORD_MIN_RE = re.compile(
    r"(?:at least|minimum(?: of)?|no fewer than|include)\s+(\d{1,2})\s*keywords?",
    re.IGNORECASE,
)
_KEYWORD_MAX_RE = re.compile(
    r"(?:no more than|maximum(?: of)?|at most|up to)\s+(\d{1,2})\s*keywords?",
    re.IGNORECASE,
)
_REFERENCE_STYLES = (
    ("vancouver", "vancouver"),
    ("author-date", "author-date"),
    ("author-year", "author-year"),
    ("harvard", "harvard"),
    ("chicago", "chicago"),
    ("number", "numbered"),
    ("apa", "apa"),
    ("mla", "mla"),
)


def load_guideline_text(path: str | Path) -> str:
    """Read a local guideline file as text."""
    source = Path(path)
    if not source.exists() or not source.is_file():
        raise GuidelineError(f"Guideline file not found: {source}")
    suffix = source.suffix.lower()
    if suffix == ".docx":
        try:
            return ingest_docx(source).text()
        except DocumentIngestError as exc:
            raise GuidelineError(f"Could not read guideline DOCX: {source}") from exc
    if suffix not in _TEXT_SUFFIXES:
        raise GuidelineError(
            f"Unsupported guideline format: {suffix or '(none)'}; use .docx, .txt, or .md"
        )
    try:
        return source.read_text(encoding="utf-8")
    except OSError as exc:
        raise GuidelineError(f"Could not read guideline file: {source}") from exc


def parse_guideline_file(path: str | Path) -> tuple[Requirement, ...]:
    """Read and parse a local guideline file."""
    source = str(Path(path))
    return parse_guidelines(load_guideline_text(path), source=source)


def _statement_stream(text: str) -> Iterator[tuple[int, str]]:
    for line_number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^[#>*\u2022]+\s*", "", line)
        line = re.sub(r"^\d+[.)]\s+", "", line)
        line = line.replace("**", "").strip()
        if not line:
            continue
        for part in re.split(r"\s*;\s*", line):
            statement = part.strip()
            if statement:
                yield line_number, statement


def _abstract_requirement(statement: str, source: str) -> Requirement | None:
    lower = statement.lower()
    if "abstract" not in lower:
        return None
    context = re.search(
        r"\babstract\b[^.;]{0,100}\b(?:must|should|include|provide|structured|"
        r"words?|limit|maximum|not exceed|no more than)\b",
        lower,
    )
    if not context and "structured abstract" not in lower:
        return None
    details: dict[str, object] = {"required": not bool(_OPTIONAL_RE.search(lower))}
    limit = _LIMIT_RE.search(lower)
    if limit:
        details["max_words"] = int(limit.group(1))
    if "structured" in lower:
        details["structured"] = True
    return Requirement(
        RequirementCategory.ABSTRACT,
        statement,
        source,
        details=details,
    )


def _keywords_requirement(statement: str, source: str) -> Requirement | None:
    lower = statement.lower()
    if "keyword" not in lower:
        return None
    if not re.search(
        r"\bkeywords?\b|\bkeyword\b.*\d|\d.*\bkeywords?\b", lower
    ):
        return None
    if not re.search(
        r"\b(?:must|should|include|provide|required?|optional|minimum|maximum|"
        r"at least|no more than|at most|up to|count|number)\b|\d",
        lower,
    ):
        return None
    details: dict[str, object] = {"required": not bool(_OPTIONAL_RE.search(lower))}
    range_match = _KEYWORD_RANGE_RE.search(lower)
    if range_match:
        details["min_keywords"] = int(range_match.group(1))
        details["max_keywords"] = int(range_match.group(2))
    else:
        minimum = _KEYWORD_MIN_RE.search(lower)
        maximum = _KEYWORD_MAX_RE.search(lower)
        if minimum:
            details["min_keywords"] = int(minimum.group(1))
        if maximum:
            details["max_keywords"] = int(maximum.group(1))
    return Requirement(
        RequirementCategory.KEYWORDS,
        statement,
        source,
        details=details,
    )


def _headings_requirement(statement: str, source: str) -> Requirement | None:
    lower = statement.lower()
    names: list[str] = []
    for match in _SECTION_RE.finditer(statement):
        canonical = _SECTION_BY_LOWER[match.group(1).lower()]
        if canonical not in names:
            names.append(canonical)
    has_heading_cue = bool(
        re.search(r"\b(?:headings?|sections?|subsection|organi[sz]e|structure)\b", lower)
    )
    has_section_list = len(names) >= 2 and bool(
        re.search(
            r"\b(?:contain|contains|include|includes|provide|provides|list|following)\b",
            lower,
        )
    )
    if not has_heading_cue and not has_section_list:
        return None
    return Requirement(
        RequirementCategory.HEADINGS,
        statement,
        source,
        details={"headings": tuple(names)},
    )


def _spelling_requirement(statement: str, source: str) -> Requirement | None:
    lower = statement.lower()
    if "spelling" not in lower and "english" not in lower:
        return None
    if not re.search(r"\b(?:spelling|english|consistent|use|should|must)\b", lower):
        return None
    style: str | None = None
    if re.search(r"\b(?:american|us)\s+english\b|\bamerican\b", lower):
        style = "american"
    elif re.search(r"\b(?:british|uk)\s+english\b|\bbritish\b", lower):
        style = "british"
    elif "australian" in lower:
        style = "australian"
    elif "canadian" in lower:
        style = "canadian"
    if style is None and "spelling" not in lower and "consistent" not in lower:
        return None
    return Requirement(
        RequirementCategory.SPELLING,
        statement,
        source,
        details={"style": style},
    )


def _reference_requirement(statement: str, source: str) -> Requirement | None:
    lower = statement.lower()
    if not re.search(r"\b(?:references?|citations?|bibliograph)\w*\b", lower):
        return None
    style: str | None = None
    for needle, canonical in _REFERENCE_STYLES:
        if needle in lower:
            style = canonical
            break
    if style is None and not re.search(
        r"\b(?:format|style|required?|include|provide|list)\b", lower
    ):
        return None
    if style is None and _LIMIT_RE.search(lower):
        return None
    return Requirement(
        RequirementCategory.REFERENCES,
        statement,
        source,
        details={"style": style},
    )


def _word_limit_requirement(statement: str, source: str) -> Requirement | None:
    lower = statement.lower()
    maximum = _LIMIT_RE.search(lower)
    minimum = _MIN_WORDS_RE.search(lower)
    if not maximum and not minimum:
        return None
    if "abstract" in lower or "keyword" in lower:
        return None
    if not re.search(
        r"\b(?:manuscripts?|papers?|articles?|submissions?|text|total|word count)\b",
        lower,
    ):
        return None
    details: dict[str, object] = {}
    if maximum:
        details["max_words"] = int(maximum.group(1))
    if minimum:
        details["min_words"] = int(minimum.group(1))
    return Requirement(
        RequirementCategory.WORD_LIMIT,
        statement,
        source,
        details=details,
    )


def _extract(statement: str, source: str) -> list[Requirement]:
    if not _REQUIREMENT_CUE_RE.search(statement):
        return []
    if re.match(r"^(?:e\.g\.|example|for example)\b", statement, re.IGNORECASE):
        return []

    found = [
        requirement
        for requirement in (
            _abstract_requirement(statement, source),
            _keywords_requirement(statement, source),
            _headings_requirement(statement, source),
            _spelling_requirement(statement, source),
            _reference_requirement(statement, source),
            _word_limit_requirement(statement, source),
        )
        if requirement is not None
    ]
    if found:
        return found
    return [
        Requirement(
            RequirementCategory.UNKNOWN,
            statement,
            source,
            recognized=False,
        )
    ]


def parse_guidelines(text: str, source: str = "<guidelines>") -> tuple[Requirement, ...]:
    """Extract explicit requirements from guideline text without inventing rules."""
    requirements: list[Requirement] = []
    seen: set[tuple[object, ...]] = set()
    for line_number, statement in _statement_stream(text):
        location = f"{source}:{line_number}"
        for requirement in _extract(statement, location):
            signature = (
                requirement.category,
                requirement.text.casefold(),
                tuple(sorted(requirement.details.items())),
            )
            if signature in seen:
                continue
            seen.add(signature)
            requirements.append(requirement)
    return tuple(requirements)

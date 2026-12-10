# ruff: noqa: E501
"""Independent final language validation and quality gate.

This module rechecks text/manuscripts after edits. It does not modify text.
It uses local deterministic checks and flags uncertain issues for review.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from manumint.agents.proofreading import ProofreadingAgent
from manumint.core.models import Block, BlockKind, Document
from manumint.integrity.checks import IntegrityChecker


@dataclass(frozen=True)
class ValidationIssue:
    severity: str  # error|warning
    category: str
    message: str
    location: str


@dataclass(frozen=True)
class QualityGateReport:
    total_sentences_evaluated: int
    total_language_issues_detected: int
    total_corrections_applied: int
    total_corrections_accepted_by_user: int
    total_suggestions_rejected: int
    remaining_unresolved_issues: int
    grammar_validation: str
    sentence_structure_validation: str
    scientific_integrity_validation: str
    author_voice_preservation: str
    document_formatting_validation: str
    status: str  # PASS|REVIEW REQUIRED|FAIL
    issues: tuple[ValidationIssue, ...] = ()


_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")
_WORD_RE = re.compile(r"\b[\w'-]+\b")


def _split_sentences(text: str) -> list[str]:
    parts = [p.strip() for p in _SENTENCE_RE.split(text.strip()) if p.strip()]
    return parts or ([text.strip()] if text.strip() else [])


def _check_structure(text: str, location: str) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for sent in _split_sentences(text):
        words = _WORD_RE.findall(sent)
        if len(words) > 60:
            issues.append(ValidationIssue(
                "warning", "Sentence structure",
                f"Very long sentence ({len(words)} words) may reduce clarity; review.", location,
            ))
        # run-on heuristic: many clauses and no terminal punctuation
        if len(words) > 45 and sent.count(",") + sent.lower().count(" and ") >= 5:
            issues.append(
                ValidationIssue(
                    "warning",
                    "Sentence structure",
                    "Possible run-on sentence; consider splitting.",
                    location,
                )
            )
        # fragment heuristic: very short non-heading sentence lacking verb-like token
        verb_re = (
            r"\b(is|are|was|were|be|been|has|have|had|do|does|did|can|may|will|"
            r"should|shows|showed|found|observed)\b"
        )
        if 0 < len(words) < 4 and not re.search(verb_re, sent.lower()):
            # avoid flagging captions/labels aggressively
            if not re.match(r"^(figure|table|fig\.|tab\.)\b", sent.lower()):
                issues.append(
                    ValidationIssue(
                        "warning",
                        "Sentence structure",
                        "Possible sentence fragment; review for completeness.",
                        location,
                    )
                )
    # repeated punctuation/space issues
    if "  " in text:
        issues.append(ValidationIssue("warning", "Punctuation/spacing", "Double spaces detected.", location))
    if re.search(r"\s+[,\.;:!?]", text):
        issues.append(ValidationIssue("error", "Punctuation", "Space before punctuation detected.", location))
    return issues


def _check_grammar(text: str, location: str) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    block = Block(kind=BlockKind.PARAGRAPH, text=text, index=0)
    result = ProofreadingAgent().review(text, block)
    if result.text != text:
        for reason in result.reasons:
            cat = reason.split(":", 1)[0].strip() or "Grammar"
            issues.append(ValidationIssue("error", cat, reason, location))
    return issues


def validate_text(text: str, *, location_prefix: str = "text") -> tuple[list[ValidationIssue], int]:
    issues: list[ValidationIssue] = []
    sentences = 0
    # split by paragraphs but evaluate all non-empty
    paragraphs = [p for p in re.split(r"\n\s*\n", text.replace("\r\n", "\n")) if p.strip()]
    if not paragraphs and text.strip():
        paragraphs = [text]
    for i, para in enumerate(paragraphs, start=1):
        loc = f"{location_prefix} paragraph {i}"
        sentences += len(_split_sentences(para))
        issues.extend(_check_grammar(para, loc))
        issues.extend(_check_structure(para, loc))
    return issues, max(sentences, 0)


def validate_document(document: Document) -> tuple[list[ValidationIssue], int]:
    issues: list[ValidationIssue] = []
    sentences = 0
    checker = IntegrityChecker()
    # integrity on whole document
    integrity = checker.check_document(document)
    for issue in integrity.issues:
        sev = "error" if issue.severity.value == "error" else "warning"
        loc = f"block {issue.block_index}" if issue.block_index is not None else "document"
        issues.append(ValidationIssue(sev, f"Scientific integrity ({issue.code.value})", issue.message, loc))

    for block in document.blocks:
        text = block.text or ""
        if not text.strip():
            continue
        loc = f"{block.kind.value} block {block.index}"
        # for tables, validate each cell line
        parts = [p for p in re.split(r"[\n\t]+", text) if p.strip()] if block.kind == BlockKind.TABLE else [text]
        for part in parts:
            sentences += len(_split_sentences(part))
            issues.extend(_check_grammar(part, loc))
            issues.extend(_check_structure(part, loc))
    return issues, sentences


def build_quality_gate_report(
    *,
    issues: list[ValidationIssue],
    sentences: int,
    applied: int,
    accepted: int,
    rejected: int,
    formatting_ok: bool = True,
    formatting_note: str = "No formatting corruption detected by local checks.",
    author_voice_note: str = "No automated voice-score used; review suggestions for voice preservation.",
) -> QualityGateReport:
    unresolved = [i for i in issues if i.severity == "error"]
    warnings = [i for i in issues if i.severity == "warning"]
    grammar_errors = [i for i in unresolved if "integrity" not in i.category.lower()]
    integrity_errors = [i for i in issues if "integrity" in i.category.lower() and i.severity == "error"]
    integrity_warnings = [i for i in issues if "integrity" in i.category.lower() and i.severity == "warning"]
    structure_warnings = [
        i
        for i in issues
        if "structure" in i.category.lower() or "punctuation" in i.category.lower()
    ]

    grammar_status = "PASS" if not grammar_errors else "FAIL"
    structure_status = "PASS" if not structure_warnings else "REVIEW REQUIRED"
    integrity_status = "PASS" if not integrity_errors else "FAIL"
    if integrity_status == "PASS" and integrity_warnings:
        integrity_status = "REVIEW REQUIRED"

    if grammar_errors or integrity_errors:
        status = "FAIL"
    elif warnings:
        status = "REVIEW REQUIRED"
    else:
        status = "PASS"

    return QualityGateReport(
        total_sentences_evaluated=sentences,
        total_language_issues_detected=len(issues),
        total_corrections_applied=applied,
        total_corrections_accepted_by_user=accepted,
        total_suggestions_rejected=rejected,
        remaining_unresolved_issues=len(unresolved),
        grammar_validation=grammar_status,
        sentence_structure_validation=structure_status,
        scientific_integrity_validation=integrity_status,
        author_voice_preservation=author_voice_note,
        document_formatting_validation=(
            ("PASS" if formatting_ok else "FAIL") + f" - {formatting_note}"
        ),
        status=status,
        issues=tuple(issues[:200]),
    )

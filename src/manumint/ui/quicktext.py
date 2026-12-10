"""Quick Text mode service: local grammar checking for pasted text.

No Streamlit. No network. Stores only feedback decisions, not full passages.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path

from docx import Document as WordDocument

from manumint.agents.compliance import ComplianceAgent
from manumint.agents.journal import JournalProfile
from manumint.agents.proofreading import ProofreadingAgent
from manumint.core.config import EditingMode, ManuMintConfig
from manumint.core.models import Block, BlockKind, Document, Suggestion
from manumint.core.session import EditingSession
from manumint.learning.store import default_learning_store
from manumint.review import ReviewSession, assess_suggestion
from manumint.ui import service

# Reuse mode labels
MODE_PROOFREADING = service.MODE_PROOFREADING
MODE_POLISHING = service.MODE_POLISHING
MODE_JOURNAL = service.MODE_JOURNAL
MODE_LABELS = service.MODE_LABELS

MAX_TEXT_CHARS = 20000
CHUNK_CHARS = 3500  # safe chunking for long inputs


@dataclass(frozen=True)
class QuickTextSuggestion:
    index: int
    block_index: int
    original: str
    proposed: str
    reason: str
    category: str
    confidence: str
    uncertainty: str
    decision: str  # pending/accepted/rejected
    flagged: bool


@dataclass(frozen=True)
class QuickTextResult:
    original_text: str
    mode_label: str
    suggestions: tuple[QuickTextSuggestion, ...]
    learning_enabled: bool
    learning_stats: dict[str, object]
    notes: tuple[str, ...] = ()

    def summary(self) -> dict[str, int]:
        total = len(self.suggestions)
        accepted = sum(1 for s in self.suggestions if s.decision == "accepted")
        rejected = sum(1 for s in self.suggestions if s.decision == "rejected")
        pending = sum(1 for s in self.suggestions if s.decision == "pending")
        return {"total": total, "accepted": accepted, "rejected": rejected, "pending": pending}


@dataclass(frozen=True)
class ValidationReport:
    total_sentences: int
    grammar_issues_detected: int
    corrections_accepted: int
    remaining_unresolved: int
    sentence_structure_warnings: int
    status: str  # PASS / REVIEW REQUIRED / FAIL
    unresolved_examples: tuple[str, ...] = ()


def _normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _split_paragraphs(text: str) -> list[str]:
    # preserve paragraph breaks: split on blank lines, keep single newlines inside
    normalized = _normalize_newlines(text)
    parts = re.split(r"\n\s*\n", normalized)
    # keep empty? no; but preserve structure by returning non-empty trimmed-end blocks
    blocks: list[str] = []
    for part in parts:
        if part.strip() == "":
            # represent empty paragraph as empty string marker only when between content
            if blocks:
                blocks.append("")
        else:
            blocks.append(part.strip("\n"))
    # remove trailing empties
    while blocks and blocks[-1] == "":
        blocks.pop()
    return blocks if blocks else ([] if normalized.strip() == "" else [normalized])


def _chunk_text(text: str, max_chars: int = CHUNK_CHARS) -> list[str]:
    """Split long text into chunks on paragraph/sentence boundaries."""
    if len(text) <= max_chars:
        return [text]
    paragraphs = re.split(r"(\n\s*\n)", _normalize_newlines(text))
    chunks: list[str] = []
    current = ""
    for part in paragraphs:
        if not part:
            continue
        if len(current) + len(part) <= max_chars:
            current += part
        else:
            if current:
                chunks.append(current)
            if len(part) <= max_chars:
                current = part
            else:
                # hard split by sentences/spaces
                remaining = part
                while len(remaining) > max_chars:
                    cut = remaining.rfind(". ", 0, max_chars)
                    if cut < max_chars // 2:
                        cut = remaining.rfind(" ", 0, max_chars)
                    if cut < max_chars // 2:
                        cut = max_chars
                    else:
                        cut = cut + 1
                    chunks.append(remaining[:cut])
                    remaining = remaining[cut:]
                current = remaining
    if current:
        chunks.append(current)
    return chunks or [text]


def build_document_from_text(text: str) -> Document:
    blocks: list[Block] = []
    paragraphs = _split_paragraphs(_normalize_newlines(text))
    for i, para in enumerate(paragraphs):
        blocks.append(Block(kind=BlockKind.PARAGRAPH, text=para, index=i, style_name="Normal"))
    return Document(blocks=blocks, source_path=None, backup_path=None)


def document_to_text(document: Document) -> str:
    # join with blank line between paragraphs; empty blocks become blank lines
    parts: list[str] = []
    for block in document.blocks:
        parts.append(block.text)
    return "\n\n".join(parts)


def _confidence_for(suggestion: Suggestion, flagged: bool) -> tuple[str, str]:
    reason = (suggestion.reason or "").lower()
    # deterministic high-precision rules
    high_markers = [
        "spelling", "punctuation", "article", "agreement", "preposition", "tense",
        "capitalization", "repeated word", "double space",
    ]
    if flagged:
        return "medium", "Flagged as a larger change; review carefully."
    if any(m in reason for m in high_markers):
        return "high", "Deterministic local rule with clear evidence."
    if suggestion.kind.value in {"grammar"}:
        return "high", "Local grammar rule."
    if suggestion.kind.value in {"clarity", "concision", "compliance", "consistency"}:
        return "medium", "Language improvement suggestion; verify meaning is preserved."
    return "medium", "Review before accepting."


def _category_for(suggestion: Suggestion) -> str:
    reason = suggestion.reason or ""
    head = reason.split(";", 1)[0].split(":", 1)[0].strip()
    if head:
        return head
    return suggestion.kind.value.title()


def _resolve_mode(mode_label: str) -> EditingMode:
    return service._resolve_mode(mode_label)  # reuse internal mapping


def analyze_quick_text(
    text: str,
    mode_label: str,
    root: Path | None = None,
    guideline: service.GuidelineRecord | None = None,
    terms: tuple[tuple[str, str], ...] = (),
    learning_enabled: bool = True,
) -> QuickTextResult:
    normalized = _normalize_newlines(text)
    if not normalized.strip():
        raise service.UIServiceError("Paste some text to check.")
    if len(normalized) > MAX_TEXT_CHARS:
        raise service.UIServiceError(
            f"Text is too long ({len(normalized)} characters). "
            f"Please use up to {MAX_TEXT_CHARS} characters per check (you can check in sections)."
        )
    if mode_label not in MODE_LABELS:
        raise service.UIServiceError(f"Unknown editing mode: {mode_label}")

    base_root = service._root(root)
    store = default_learning_store(base_root) if learning_enabled else None

    agent = None
    if guideline is not None:
        try:
            agent = ComplianceAgent.from_guideline_file(guideline.path)
        except Exception as exc:
            raise service.UIServiceError(f"Could not read the guideline file: {exc}") from exc

    mode = _resolve_mode(mode_label)
    profile = None
    if mode_label == MODE_JOURNAL and terms:
        profile = JournalProfile(preferred_terms=dict(terms))
    elif mode_label == MODE_JOURNAL and not terms:
        mode = EditingMode.PROOFREADING

    # Build full document for stable block indices, then analyze in safe chunks.
    full_document = build_document_from_text(normalized)
    suggestions: list[QuickTextSuggestion] = []
    notes: list[str] = []
    global_index = 0

    ranges: list[list[Block]] = []
    current: list[Block] = []
    current_len = 0
    for block in full_document.blocks:
        block_len = len(block.text)
        if current and (current_len + block_len > CHUNK_CHARS):
            ranges.append(current)
            current = []
            current_len = 0
        current.append(block)
        current_len += block_len
    if current:
        ranges.append(current)
    if not ranges:
        ranges = [[]]

    for block_group in ranges:
        if not block_group:
            continue
        document = Document(
            blocks=[
                Block(
                    kind=b.kind,
                    text=b.text,
                    index=b.index,
                    style_name=b.style_name,
                    meta=dict(b.meta),
                )
                for b in block_group
            ],
            source_path=None,
            backup_path=None,
        )
        result = EditingSession(
            ManuMintConfig(editing_mode=mode),
            journal_profile=profile,
            compliance_agent=agent,
        ).propose(document)
        notes.extend(result.notes)
        review = ReviewSession(document, result.suggestions)
        for item in review.items:
            sug = item.suggestion
            if store is not None and store.is_suppressed(
                reason=sug.reason, original=sug.original, proposed=sug.proposed
            ):
                continue
            preferred = None
            if store is not None:
                preferred = store.preferred_replacement(reason=sug.reason, original=sug.original)
            proposed = preferred if preferred and preferred != sug.original else sug.proposed
            if proposed == sug.original:
                continue
            real_sug = (
                sug
                if proposed == sug.proposed
                else replace(
                    sug,
                    proposed=proposed,
                    reason=sug.reason + "; Learned preference",
                )
            )
            assessment = assess_suggestion(real_sug)
            confidence, uncertainty = _confidence_for(real_sug, assessment.flagged)
            suggestions.append(
                QuickTextSuggestion(
                    index=global_index,
                    block_index=real_sug.block_index,
                    original=real_sug.original,
                    proposed=real_sug.proposed,
                    reason=real_sug.reason,
                    category=_category_for(real_sug),
                    confidence=confidence,
                    uncertainty=uncertainty,
                    decision="pending",
                    flagged=assessment.flagged,
                )
            )
            global_index += 1

    if len(ranges) > 1:
        notes.append(f"Long text processed safely in {len(ranges)} chunks.")

    learning_stats = (
        store.stats()
        if store is not None
        else {"enabled": False, "total": 0, "accepted": 0, "rejected": 0, "modified": 0}
    )
    # dedupe notes
    seen = set()
    uniq_notes = []
    for n in notes:
        if n not in seen:
            uniq_notes.append(n)
            seen.add(n)

    return QuickTextResult(
        original_text=normalized,
        mode_label=mode_label,
        suggestions=tuple(suggestions),
        learning_enabled=learning_enabled,
        learning_stats=learning_stats,
        notes=tuple(uniq_notes),
    )


def apply_decision(result: QuickTextResult, index: int, decision: str) -> QuickTextResult:
    if decision not in {"pending", "accepted", "rejected"}:
        raise service.UIServiceError("Invalid decision.")
    updated: list[QuickTextSuggestion] = []
    found = False
    for s in result.suggestions:
        if s.index == index:
            updated.append(replace(s, decision=decision))
            found = True
        else:
            updated.append(s)
    if not found:
        raise service.UIServiceError("Suggestion not found.")
    return replace(result, suggestions=tuple(updated))


def accept_all(result: QuickTextResult) -> QuickTextResult:
    return replace(
        result,
        suggestions=tuple(replace(s, decision="accepted") for s in result.suggestions),
    )


def reject_all(result: QuickTextResult) -> QuickTextResult:
    return replace(
        result,
        suggestions=tuple(replace(s, decision="rejected") for s in result.suggestions),
    )


def reset_all(result: QuickTextResult) -> QuickTextResult:
    return replace(
        result,
        suggestions=tuple(replace(s, decision="pending") for s in result.suggestions),
    )


def compute_corrected_text(result: QuickTextResult) -> str:
    """Apply accepted suggestions to the original text."""
    # Rebuild via document to handle duplicates safely by block index.
    doc = build_document_from_text(result.original_text)
    # map block_index to accepted proposal (last accepted wins; but should be one per block)
    accepted_by_block: dict[int, str] = {}
    for s in result.suggestions:
        if s.decision == "accepted":
            accepted_by_block[s.block_index] = s.proposed
    for block in doc.blocks:
        if block.index in accepted_by_block:
            block.text = accepted_by_block[block.index]
    return document_to_text(doc)


def record_feedback_for_result(
    result: QuickTextResult,
    *,
    root: Path | None = None,
    source: str = "quick_text",
) -> int:
    """Persist accept/reject decisions to local learning store. Returns count recorded."""
    if not result.learning_enabled:
        return 0
    store = default_learning_store(service._root(root))
    count = 0
    for s in result.suggestions:
        if s.decision not in {"accepted", "rejected"}:
            continue
        store.record_decision(
            decision=s.decision,
            kind=s.category,
            reason=s.reason,
            original=s.original,
            proposed=s.proposed,
            final_text=s.proposed if s.decision == "accepted" else s.original,
            source=source,
        )
        count += 1
    return count


def validate_corrected_text(corrected_text: str) -> ValidationReport:
    """Independently recheck corrected text for remaining grammar issues."""
    normalized = _normalize_newlines(corrected_text)
    if not normalized.strip():
        return ValidationReport(
            total_sentences=0,
            grammar_issues_detected=0,
            corrections_accepted=0,
            remaining_unresolved=0,
            sentence_structure_warnings=0,
            status="PASS",
            unresolved_examples=(),
        )
    # sentence count (simple)
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", normalized.strip()) if s.strip()]
    total_sentences = max(1, len(sentences))

    # independent grammar check using proofreading agent directly
    doc = build_document_from_text(normalized)
    unresolved: list[str] = []
    structure_warnings = 0
    proof = ProofreadingAgent()
    for block in doc.blocks:
        if not block.text.strip():
            continue
        res = proof.review(block.text, block)
        if res.text != block.text and res.reasons:
            for reason in res.reasons:
                unresolved.append(reason)
        # structure warnings: very long sentences / possible run-on
        for sent in re.split(r"(?<=[.!?])\s+", block.text.strip()):
            words = [w for w in sent.split() if w]
            if len(words) > 60:
                structure_warnings += 1
            # simple run-on heuristic: many commas/and and very long
            if len(words) > 45 and sent.count(",") >= 4:
                structure_warnings += 1

    remaining = len(unresolved)
    # determine status
    if remaining == 0 and structure_warnings == 0:
        status = "PASS"
    elif remaining == 0:
        status = "REVIEW REQUIRED"
    else:
        status = "FAIL"

    examples = tuple(unresolved[:5])
    return ValidationReport(
        total_sentences=total_sentences,
        grammar_issues_detected=0,  # filled by caller context
        corrections_accepted=0,    # filled by caller context
        remaining_unresolved=remaining,
        sentence_structure_warnings=structure_warnings,
        status=status,
        unresolved_examples=examples,
    )


def make_validation_report(result: QuickTextResult) -> ValidationReport:
    corrected = compute_corrected_text(result)
    base = validate_corrected_text(corrected)
    summary = result.summary()
    detected = summary["total"]
    accepted = summary["accepted"]
    status = base.status
    # No PASS if known unresolved grammar errors remain (base already enforces)
    # Also no PASS if there are pending suggestions? spec says unresolved grammar errors remain.
    if summary["pending"] > 0 and status == "PASS":
        status = "REVIEW REQUIRED"
    return ValidationReport(
        total_sentences=base.total_sentences,
        grammar_issues_detected=detected,
        corrections_accepted=accepted,
        remaining_unresolved=base.remaining_unresolved,
        sentence_structure_warnings=base.sentence_structure_warnings,
        status=status,
        unresolved_examples=base.unresolved_examples,
    )


def export_text_as_txt(text: str) -> bytes:
    # preserve paragraph breaks and unicode
    normalized = _normalize_newlines(text)
    return normalized.encode("utf-8")


def export_text_as_docx(text: str) -> bytes:
    normalized = _normalize_newlines(text)
    doc = WordDocument()
    # preserve paragraph breaks: split on double newlines
    paragraphs = re.split(r"\n\s*\n", normalized)
    if not paragraphs:
        paragraphs = [normalized]
    for para in paragraphs:
        # keep single line breaks within paragraph
        p = doc.add_paragraph()
        lines = para.split("\n")
        for i, line in enumerate(lines):
            if i > 0:
                p.add_run().add_break()
            p.add_run(line)
    from io import BytesIO
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()

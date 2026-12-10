# ruff: noqa: E501
"""UI-agnostic application service for the local ManuMint web interface.

This module contains no Streamlit code. It adapts the manuscript pipeline,
review session, reporting, compliance, and evaluation modules for the interface,
so the UI can be tested and replaced independently of the backend.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import uuid
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from manumint.agents.compliance import ComplianceAgent
from manumint.agents.journal import JournalProfile
from manumint.compliance.models import CheckStatus, ComplianceReport
from manumint.core.config import EditingMode, ManuMintConfig
from manumint.core.models import Document, ReviewDecision
from manumint.core.session import EditingResult, EditingSession
from manumint.evaluation import BenchmarkReport, run_benchmark
from manumint.io import DocxManuscript
from manumint.reporting import (
    AuditLog,
    EditingReport,
    build_editing_report,
    format_editing_report,
)
from manumint.review import ReviewSession, export_accepted

MODE_PROOFREADING = "Proofreading"
MODE_POLISHING = "Academic polishing"
MODE_JOURNAL = "Journal compliance"
MODE_LABELS = (MODE_PROOFREADING, MODE_POLISHING, MODE_JOURNAL)

MAX_UPLOAD_BYTES = 50 * 1024 * 1024
_DOCX_SUFFIXES = {".docx"}
_GUIDELINE_SUFFIXES = {".txt", ".md", ".docx"}
_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")


class UIServiceError(RuntimeError):
    """Raised when an interface action cannot be completed."""


class UIStorageError(UIServiceError):
    """Raised when local UI storage cannot be read or written."""


@dataclass(frozen=True)
class ManuscriptRecord:
    """A local, app-managed copy of an uploaded manuscript."""

    path: Path
    name: str
    sha256: str
    bytes: int


@dataclass(frozen=True)
class GuidelineRecord:
    """A local, app-managed copy of an uploaded guideline file."""

    path: Path
    name: str
    sha256: str
    bytes: int


@dataclass(frozen=True)
class GuidelineRow:
    """One extracted guideline requirement, for display."""

    category: str
    text: str
    source: str
    recognized: bool


@dataclass(frozen=True)
class ComplianceRow:
    """One checklist row, for display."""

    requirement: str
    category: str
    status: str
    detail: str
    source: str


@dataclass(frozen=True)
class AnalysisBundle:
    """Everything the interface needs for one manuscript review pass."""

    manuscript: ManuscriptRecord
    document: Document
    result: EditingResult
    review: ReviewSession
    mode_label: str
    guideline: GuidelineRecord | None = None
    terms: tuple[tuple[str, str], ...] = ()

    @property
    def mode(self) -> str:
        return self.result.mode.value

    def summary(self):
        return self.review.summary()


@dataclass(frozen=True)
class HistoryEntry:
    """One completed pass recorded under the local UI workspace."""

    entry_id: str
    created_at: str
    document_name: str
    mode_label: str
    accepted: int
    rejected: int
    pending: int
    flagged: int
    output_name: str | None
    report_name: str

    def as_dict(self) -> dict[str, object]:
        return {
            "entry_id": self.entry_id,
            "created_at": self.created_at,
            "document_name": self.document_name,
            "mode_label": self.mode_label,
            "accepted": self.accepted,
            "rejected": self.rejected,
            "pending": self.pending,
            "flagged": self.flagged,
            "output_name": self.output_name,
            "report_name": self.report_name,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> HistoryEntry:
        return cls(
            entry_id=str(data.get("entry_id", "")),
            created_at=str(data.get("created_at", "")),
            document_name=str(data.get("document_name", "")),
            mode_label=str(data.get("mode_label", "")),
            accepted=int(data.get("accepted", 0) or 0),
            rejected=int(data.get("rejected", 0) or 0),
            pending=int(data.get("pending", 0) or 0),
            flagged=int(data.get("flagged", 0) or 0),
            output_name=(
                None if data.get("output_name") in (None, "") else str(data["output_name"])
            ),
            report_name=str(data.get("report_name", "")),
        )


def default_root() -> Path:
    """Return the local workspace root (override with ``MANUMINT_UI_ROOT``)."""
    override = os.environ.get("MANUMINT_UI_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    return (Path.cwd() / "data" / "runtime" / "ui_workspace").resolve()


def _ensure_dir(path: Path) -> Path:
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise UIStorageError(f"Could not create local folder: {path}") from exc
    return path


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_name(filename: str, fallback: str) -> str:
    base = Path(filename or "").name
    cleaned = _SAFE_RE.sub("_", base).strip("._")
    if not cleaned:
        cleaned = fallback
    return cleaned[:120]


def _unique_path(directory: Path, filename: str) -> Path:
    candidate = directory / filename
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    suffix = candidate.suffix
    for counter in range(1, 1000):
        candidate = directory / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
    raise UIStorageError("Could not choose a unique local filename.")


def _save_bytes(
    directory: Path,
    filename: str,
    data: bytes,
    suffix: str,
    fallback: str,
) -> tuple[Path, str, int]:
    if not data:
        raise UIServiceError("The uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise UIServiceError("The uploaded file is larger than the 50 MB interface limit.")
    stem = Path(filename or fallback).stem
    safe_stem = _safe_name(stem, fallback)
    safe_suffix = suffix.lower()
    _ensure_dir(directory)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    target = _unique_path(directory, f"{stamp}_{uuid.uuid4().hex[:8]}_{safe_stem}{safe_suffix}")
    try:
        with target.open("xb") as handle:
            handle.write(data)
    except OSError as exc:
        raise UIStorageError(f"Could not store the file locally: {target}") from exc
    return target, _digest(data), len(data)


def save_manuscript(data: bytes, filename: str, root: Path | None = None) -> ManuscriptRecord:
    """Store an uploaded DOCX without ever overwriting an existing file."""
    suffix = Path(filename or "").suffix.lower()
    if suffix not in _DOCX_SUFFIXES:
        raise UIServiceError("Please upload a .docx manuscript.")
    base = Path(filename or "manuscript.docx").name
    path, sha256, size = _save_bytes(
        _ensure_dir(_root(root) / "uploads"), base, data, ".docx", "manuscript"
    )
    return ManuscriptRecord(path=path, name=base, sha256=sha256, bytes=size)


def save_guidelines(data: bytes, filename: str, root: Path | None = None) -> GuidelineRecord:
    """Store an uploaded guideline file without overwriting an existing file."""
    suffix = Path(filename or "").suffix.lower()
    if suffix not in _GUIDELINE_SUFFIXES:
        raise UIServiceError("Guidelines must be a .txt, .md, or .docx file.")
    base = Path(filename or "guidelines.txt").name
    path, sha256, size = _save_bytes(
        _ensure_dir(_root(root) / "guidelines"), base, data, suffix, "guidelines"
    )
    return GuidelineRecord(path=path, name=base, sha256=sha256, bytes=size)


def parse_terms(text: str) -> tuple[tuple[str, str], ...]:
    """Parse ``source=target`` lines for journal-specific terminology."""
    terms: list[tuple[str, str]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" not in stripped:
            raise UIServiceError(f"Term line {number} must use SOURCE=TARGET: {stripped}")
        source, target = (part.strip() for part in stripped.split("=", 1))
        if not source or not target:
            raise UIServiceError(f"Term line {number} has an empty side: {stripped}")
        terms.append((source, target))
    return tuple(terms)


def _resolve_mode(mode_label: str) -> EditingMode:
    if mode_label == MODE_POLISHING:
        return EditingMode.ACADEMIC_POLISHING
    if mode_label == MODE_JOURNAL:
        return EditingMode.JOURNAL_SPECIFIC
    if mode_label != MODE_PROOFREADING:
        raise UIServiceError(f"Unknown editing mode: {mode_label}")
    return EditingMode.PROOFREADING


def _apply_learning_to_suggestions(suggestions, root: Path | None = None):
    """Apply local learned preferences: suppress rejected patterns, prefer learned replacements."""
    try:
        from manumint.learning.store import default_learning_store
        store = default_learning_store(_root(root))
    except Exception:
        return tuple(suggestions)
    out = []
    for sug in suggestions:
        if store.is_suppressed(reason=sug.reason, original=sug.original, proposed=sug.proposed):
            continue
        preferred = store.preferred_replacement(reason=sug.reason, original=sug.original)
        if preferred and preferred != sug.original and preferred != sug.proposed:
            try:
                sug = replace(sug, proposed=preferred, reason=sug.reason + "; Learned preference")
            except Exception:
                pass
        elif preferred == sug.original:
            continue
        out.append(sug)
    return tuple(out)


def analyze(
    manuscript: ManuscriptRecord,
    mode_label: str,
    root: Path | None = None,
    guideline: GuidelineRecord | None = None,
    terms: tuple[tuple[str, str], ...] = (),
    use_learning: bool = True,
) -> AnalysisBundle:
    """Run the local pipeline and prepare an immutable review session."""
    if mode_label not in MODE_LABELS:
        raise UIServiceError(f"Unknown editing mode: {mode_label}")

    agent = None
    if guideline is not None:
        try:
            agent = ComplianceAgent.from_guideline_file(guideline.path)
        except Exception as exc:  # guideline parsing is user-data driven
            raise UIServiceError(f"Could not read the guideline file: {exc}") from exc

    profile = None
    mode = _resolve_mode(mode_label)
    if mode_label == MODE_JOURNAL:
        if terms:
            profile = JournalProfile(preferred_terms=dict(terms))
        else:
            mode = EditingMode.PROOFREADING

    try:
        source = DocxManuscript(manuscript.path)
    except Exception as exc:
        raise UIServiceError(f"Could not read the DOCX manuscript: {exc}") from exc

    result = EditingSession(
        ManuMintConfig(editing_mode=mode),
        journal_profile=profile,
        compliance_agent=agent,
    ).propose(source.document)
    suggestions = result.suggestions
    if use_learning:
        suggestions = _apply_learning_to_suggestions(suggestions, root=root)
        result = replace(result, suggestions=tuple(suggestions))
    review = ReviewSession(source.document, result.suggestions)
    return AnalysisBundle(
        manuscript=manuscript,
        document=source.document,
        result=result,
        review=review,
        mode_label=mode_label,
        guideline=guideline,
        terms=terms,
    )


def reanalyze(bundle: AnalysisBundle, root: Path | None = None) -> AnalysisBundle:
    """Re-run analysis with the bundle's manuscript, mode, guideline, and terms."""
    return analyze(
        bundle.manuscript,
        bundle.mode_label,
        root=root,
        guideline=bundle.guideline,
        terms=bundle.terms,
    )


def decide(bundle: AnalysisBundle, index: int, decision: ReviewDecision) -> AnalysisBundle:
    """Apply one explicit author decision and return a new bundle."""
    review = bundle.review.decide(index, decision)
    return replace(bundle, review=review)


def accept(bundle: AnalysisBundle, index: int) -> AnalysisBundle:
    return decide(bundle, index, ReviewDecision.ACCEPTED)


def reject(bundle: AnalysisBundle, index: int) -> AnalysisBundle:
    return decide(bundle, index, ReviewDecision.REJECTED)


def accept_all(bundle: AnalysisBundle) -> AnalysisBundle:
    return replace(bundle, review=bundle.review.accept_all())


def reject_all(bundle: AnalysisBundle) -> AnalysisBundle:
    return replace(bundle, review=bundle.review.reject_all())


def reset_all(bundle: AnalysisBundle) -> AnalysisBundle:
    return replace(bundle, review=bundle.review.decide_all(ReviewDecision.PENDING))


def export_reviewed(bundle: AnalysisBundle, root: Path | None = None) -> Path:
    """Export accepted edits to a new DOCX under the local workspace."""
    summary = bundle.review.summary()
    if summary.accepted == 0:
        raise UIServiceError("Accept at least one suggestion before exporting.")
    output_dir = _ensure_dir(_root(root) / "outputs")
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    stem = _safe_name(bundle.manuscript.path.stem, "manuscript")
    target = _unique_path(output_dir, f"{stamp}_{stem}_manumint_reviewed.docx")
    manuscript = DocxManuscript(bundle.manuscript.path)
    try:
        return export_accepted(bundle.review, manuscript, target, overwrite=False)
    except Exception as exc:
        raise UIServiceError(f"Could not export the reviewed manuscript: {exc}") from exc


def build_report(bundle: AnalysisBundle, include_text: bool = False) -> EditingReport:
    """Build the local editing report for the current review state."""
    return build_editing_report(
        bundle.review,
        bundle.document,
        bundle.result,
        include_text=include_text,
        document_name=bundle.manuscript.name,
    )


def reason_counts(report: EditingReport) -> dict[str, int]:
    """Count suggestion-reason categories for the quality summary."""
    counts: dict[str, int] = {}
    for suggestion in report.suggestions:
        for clause in suggestion.reason.split(";"):
            label = clause.strip().split(":", 1)[0].strip()
            if label:
                counts[label] = counts.get(label, 0) + 1
    return dict(sorted(counts.items()))


def format_report_text(report: EditingReport) -> str:
    """Render a stored report for the interface."""
    return format_editing_report(report)


def record_pass(
    bundle: AnalysisBundle,
    root: Path | None = None,
    output_path: Path | None = None,
    include_text: bool = False,
) -> HistoryEntry:
    """Write a report and append a summary to the local history index."""
    base = _root(root)
    history_dir = _ensure_dir(base / "history")
    report = build_report(bundle, include_text=include_text)
    entry_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    report_name = f"{entry_id}.json"
    report_path = history_dir / report_name
    try:
        report_path.write_text(report.to_json() + "\n", encoding="utf-8")
    except OSError as exc:
        raise UIStorageError(f"Could not write the local report: {report_path}") from exc

    summary = bundle.review.summary()
    entry = HistoryEntry(
        entry_id=entry_id,
        created_at=report.created_at,
        document_name=bundle.manuscript.name,
        mode_label=bundle.mode_label,
        accepted=summary.accepted,
        rejected=summary.rejected,
        pending=summary.pending,
        flagged=summary.flagged,
        output_name=output_path.name if output_path is not None else None,
        report_name=report_name,
    )
    try:
        with (history_dir / "index.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry.as_dict(), ensure_ascii=False) + "\n")
    except OSError as exc:
        raise UIStorageError("Could not update the local history index.") from exc

    if output_path is not None:
        try:
            AuditLog(base / "audit.jsonl").append(report)
        except Exception:
            pass
    return entry


def list_history(root: Path | None = None) -> tuple[HistoryEntry, ...]:
    """Return local history entries, newest first."""
    index = _root(root) / "history" / "index.jsonl"
    if not index.exists():
        return ()
    entries: list[HistoryEntry] = []
    try:
        with index.open("r", encoding="utf-8") as handle:
            for number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise UIStorageError(
                        f"Local history index is invalid at line {number}."
                    ) from exc
                if not isinstance(data, dict):
                    raise UIStorageError(f"Local history index is invalid at line {number}.")
                entries.append(HistoryEntry.from_dict(data))
    except OSError as exc:
        raise UIStorageError("Could not read the local history index.") from exc
    return tuple(reversed(entries))


def get_history_entry(entry_id: str, root: Path | None = None) -> HistoryEntry:
    for entry in list_history(root):
        if entry.entry_id == entry_id:
            return entry
    raise UIStorageError(f"History entry not found: {entry_id}")


def report_path(entry: HistoryEntry, root: Path | None = None) -> Path:
    return _root(root) / "history" / entry.report_name


def read_report(entry: HistoryEntry, root: Path | None = None) -> EditingReport:
    path = report_path(entry, root)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise UIStorageError(f"Could not read the local report: {path}") from exc
    except json.JSONDecodeError as exc:
        raise UIStorageError(f"Local report is invalid JSON: {path}") from exc
    return EditingReport.from_dict(payload)


def output_path(entry: HistoryEntry, root: Path | None = None) -> Path | None:
    if not entry.output_name:
        return None
    path = _root(root) / "outputs" / entry.output_name
    return path if path.exists() else None


def delete_history_entry(entry_id: str, root: Path | None = None) -> bool:
    """Delete one history entry and its report; the index is rewritten safely."""
    base = _root(root)
    history_dir = base / "history"
    index = history_dir / "index.jsonl"
    if not index.exists():
        return False
    try:
        lines = index.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise UIStorageError("Could not read the local history index.") from exc

    kept: list[str] = []
    found = False
    for line in lines:
        if not line.strip():
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError as exc:
            raise UIStorageError("Local history index is invalid.") from exc
        if isinstance(data, dict) and data.get("entry_id") == entry_id:
            found = True
            report_name = str(data.get("report_name", ""))
            if report_name:
                try:
                    (history_dir / report_name).unlink(missing_ok=True)
                except OSError:
                    pass
            continue
        kept.append(line)
    if not found:
        return False
    temp = index.with_suffix(".jsonl.tmp")
    try:
        temp.write_text("\n".join(kept) + ("\n" if kept else ""), encoding="utf-8")
        temp.replace(index)
    except OSError as exc:
        raise UIStorageError("Could not update the local history index.") from exc
    return True


def storage_summary(root: Path | None = None) -> dict[str, object]:
    """Describe local UI storage for a transparent privacy panel."""
    base = _root(root)
    folders = ("uploads", "guidelines", "outputs", "history")
    details: dict[str, dict[str, int]] = {}
    total_bytes = 0
    for folder in folders:
        path = base / folder
        files = 0
        size = 0
        if path.exists():
            for item in path.rglob("*"):
                if item.is_file():
                    files += 1
                    try:
                        size += item.stat().st_size
                    except OSError:
                        pass
        details[folder] = {"files": files, "bytes": size}
        total_bytes += size
    audit = base / "audit.jsonl"
    if audit.exists():
        try:
            total_bytes += audit.stat().st_size
        except OSError:
            pass
    return {"root": str(base), "folders": details, "total_bytes": total_bytes}


def clear_local_data(root: Path | None = None) -> int:
    """Delete app-managed local files (uploads, guidelines, outputs, history)."""
    base = _root(root)
    removed = 0
    for folder in ("uploads", "guidelines", "outputs", "history"):
        path = base / folder
        if not path.exists():
            continue
        for item in path.rglob("*"):
            if item.is_file():
                removed += 1
        try:
            shutil.rmtree(path)
        except OSError as exc:
            raise UIStorageError(f"Could not delete local folder: {path}") from exc
    audit = base / "audit.jsonl"
    if audit.exists():
        try:
            audit.unlink()
            removed += 1
        except OSError:
            pass
    return removed


def run_local_benchmark(root: Path | None = None, record: bool = True) -> BenchmarkReport:
    """Run the offline evaluation benchmark for the Quality Assessment screen."""
    report = run_benchmark()
    if record:
        try:
            learning_store(root).record_benchmark(
                report, version=learning_store(root).active_config_version()
            )
        except Exception:
            pass
    return report


def validate_bundle(bundle: AnalysisBundle, root: Path | None = None):
    """Run independent final validation on the accepted (corrected) document."""
    from manumint.learning.validation import build_quality_gate_report, validate_document

    corrected = bundle.review.accepted_document()
    issues, sentences = validate_document(corrected)
    summary = bundle.review.summary()
    # formatting check: export dry-run not possible here; we rely on structural equality
    formatting_ok = len(corrected.blocks) == len(bundle.document.blocks)
    report = build_quality_gate_report(
        issues=issues,
        sentences=sentences,
        applied=summary.accepted + summary.rejected + summary.pending,
        accepted=summary.accepted,
        rejected=summary.rejected,
        formatting_ok=formatting_ok,
        formatting_note=(
            "Block structure preserved." if formatting_ok else "Block structure changed."
        ),
    )
    # persist learning decisions for reviewed items (accepted/rejected)
    try:
        record_document_feedback(bundle, root=root)
    except Exception:
        pass
    return report


def guideline_rows(guideline: GuidelineRecord) -> tuple[GuidelineRow, ...]:
    """List extracted guideline requirements for display."""
    try:
        agent = ComplianceAgent.from_guideline_file(guideline.path)
    except Exception as exc:
        raise UIServiceError(f"Could not read the guideline file: {exc}") from exc
    return tuple(
        GuidelineRow(
            category=requirement.category.value,
            text=requirement.text,
            source=requirement.source,
            recognized=requirement.recognized,
        )
        for requirement in agent.requirements
    )


def compliance_rows(
    guideline: GuidelineRecord,
    document: Document,
) -> tuple[ComplianceRow, ...]:
    """Check a document against an uploaded guideline for preview."""
    try:
        report = ComplianceAgent.from_guideline_file(guideline.path).check(document)
    except Exception as exc:
        raise UIServiceError(f"Could not check the guideline file: {exc}") from exc
    return tuple(
        ComplianceRow(
            requirement=item.requirement.text,
            category=item.requirement.category.value,
            status=item.status.value,
            detail=item.detail,
            source=item.requirement.source,
        )
        for item in report.items
    )


def compliance_counts(report: ComplianceReport) -> dict[str, int]:
    counts = {status.value: 0 for status in CheckStatus}
    for item in report.items:
        counts[item.status.value] += 1
    return counts


def record_document_feedback(bundle: AnalysisBundle, root: Path | None = None) -> int:
    """Record accepted/rejected document suggestions into the local learning store.

    Stores suggestion-level decisions only (no full manuscript).
    """
    from manumint.learning.store import default_learning_store

    store = default_learning_store(_root(root))
    count = 0
    for item in bundle.review.items:
        if item.pending:
            continue
        sug = item.suggestion
        store.record_decision(
            decision=item.decision,
            kind=sug.kind.value,
            reason=sug.reason,
            original=sug.original,
            proposed=sug.proposed,
            final_text=sug.proposed if item.accepted else sug.original,
            source="document",
        )
        count += 1
    return count


def learning_store(root: Path | None = None):
    from manumint.learning.store import default_learning_store

    return default_learning_store(_root(root))


def _root(root: Path | None) -> Path:
    return (root or default_root()).expanduser().resolve()

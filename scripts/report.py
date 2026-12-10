"""Write a local editing report for a manuscript without exporting it.

Examples:
    python scripts/report.py manuscript.docx --output manuscript_report.json
    python scripts/report.py manuscript.docx --mode academic_polishing `
        --accept-all --include-text --output manuscript_report.json
    python scripts/report.py manuscript.docx --guidelines guidelines.txt `
        --audit .manumint/audit.jsonl

Reports are local only. Suggestion text is redacted unless ``--include-text`` is
given; hashes and lengths are always recorded.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from manumint.agents.compliance import ComplianceAgent  # noqa: E402
from manumint.agents.journal import JournalProfile  # noqa: E402
from manumint.compliance import GuidelineError  # noqa: E402
from manumint.core.config import EditingMode, ManuMintConfig  # noqa: E402
from manumint.core.session import EditingSession  # noqa: E402
from manumint.io import DocxManuscript  # noqa: E402
from manumint.reporting import (  # noqa: E402
    AuditError,
    AuditLog,
    build_editing_report,
    format_editing_report,
)
from manumint.review import ReviewSession  # noqa: E402


def _parse_terms(values: list[str]) -> dict[str, str]:
    terms: dict[str, str] = {}
    for value in values:
        if "=" not in value:
            raise argparse.ArgumentTypeError(f"Expected SOURCE=TARGET, got: {value}")
        source, target = value.split("=", 1)
        terms[source] = target
    return terms


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="report", description=__doc__)
    parser.add_argument("source", type=Path, help="DOCX manuscript (read-only).")
    parser.add_argument(
        "--mode",
        choices=[mode.value for mode in EditingMode],
        default=EditingMode.PROOFREADING.value,
    )
    parser.add_argument(
        "--journal-term",
        action="append",
        default=[],
        metavar="SOURCE=TARGET",
        help="User-supplied terminology for journal_specific mode.",
    )
    parser.add_argument("--guidelines", type=Path, help="Optional guideline file for a checklist.")
    parser.add_argument("--output", type=Path, help="Destination JSON report.")
    parser.add_argument("--audit", type=Path, help="Append this pass to a JSONL audit history.")
    parser.add_argument(
        "--include-text",
        action="store_true",
        help="Keep suggestion text in the report.",
    )
    parser.add_argument("--accept-all", action="store_true")
    parser.add_argument("--reject-all", action="store_true")
    args = parser.parse_args(argv)

    if args.accept_all and args.reject_all:
        parser.error("--accept-all and --reject-all cannot be combined.")

    profile = None
    if args.mode == EditingMode.JOURNAL_SPECIFIC.value:
        terms = _parse_terms(args.journal_term)
        if not terms:
            parser.error(
                "journal_specific mode requires at least one --journal-term SOURCE=TARGET."
            )
        profile = JournalProfile(preferred_terms=terms)

    compliance_agent = None
    if args.guidelines:
        try:
            compliance_agent = ComplianceAgent.from_guideline_file(args.guidelines)
        except GuidelineError as exc:
            parser.error(str(exc))

    manuscript = DocxManuscript(args.source)
    result = EditingSession(
        ManuMintConfig(editing_mode=EditingMode(args.mode)),
        journal_profile=profile,
        compliance_agent=compliance_agent,
    ).propose(manuscript.document)
    session = ReviewSession(manuscript.document, result.suggestions)
    if args.accept_all:
        session = session.accept_all()
    if args.reject_all:
        session = session.reject_all()

    report = build_editing_report(
        session,
        manuscript.document,
        result,
        include_text=args.include_text,
        document_name=manuscript.source.name,
    )
    try:
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(report.to_json() + "\n", encoding="utf-8")
            print(f"Wrote report: {args.output}")
        if args.audit:
            path = AuditLog(args.audit).append(report)
            print(f"Appended audit entry: {path}")
    except (OSError, AuditError) as exc:
        print(f"Could not write report or audit log: {exc}", file=sys.stderr)
        return 1

    print()
    print(format_editing_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

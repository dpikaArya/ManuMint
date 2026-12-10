"""Review ManuMint suggestions and export only the accepted edits.

Examples:
    python scripts/review.py manuscript.docx --mode academic_polishing
    python scripts/review.py manuscript.docx --mode proofreading --accept-all `
        --output manuscript_reviewed.docx
    python scripts/review.py manuscript.docx --guidelines guidelines.txt --interactive `
        --output manuscript_reviewed.docx
    python scripts/review.py manuscript.docx --accept-all --output manuscript_reviewed.docx `
        --report manuscript_report.json --audit .manumint/audit.jsonl

The source manuscript is never modified. ``--output`` writes a fresh DOCX built
from the source with accepted suggestions applied.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from manumint.agents.compliance import ComplianceAgent  # noqa: E402
from manumint.agents.journal import JournalProfile  # noqa: E402
from manumint.compliance import GuidelineError, format_report  # noqa: E402
from manumint.core.config import EditingMode, ManuMintConfig  # noqa: E402
from manumint.core.session import EditingResult, EditingSession  # noqa: E402
from manumint.io import DocxManuscript  # noqa: E402
from manumint.reporting import (  # noqa: E402
    AuditError,
    AuditLog,
    build_editing_report,
    format_editing_report,
)
from manumint.review import ReviewSession, export_accepted  # noqa: E402


def _parse_terms(values: list[str]) -> dict[str, str]:
    terms: dict[str, str] = {}
    for value in values:
        if "=" not in value:
            raise argparse.ArgumentTypeError(f"Expected SOURCE=TARGET, got: {value}")
        source, target = value.split("=", 1)
        terms[source] = target
    return terms


def _write_report_artifacts(
    args: argparse.Namespace,
    session: ReviewSession,
    manuscript: DocxManuscript,
    result: EditingResult,
) -> int:
    if not (args.report or args.audit):
        return 0
    report = build_editing_report(
        session,
        manuscript.document,
        result,
        include_text=args.report_text,
        document_name=manuscript.source.name,
    )
    try:
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(report.to_json() + "\n", encoding="utf-8")
            print(f"Wrote report: {args.report}")
        if args.audit:
            audit_report = report
            if args.audit_text and not args.report_text:
                audit_report = build_editing_report(
                    session,
                    manuscript.document,
                    result,
                    include_text=True,
                    document_name=manuscript.source.name,
                )
            path = AuditLog(args.audit).append(audit_report)
            print(f"Appended audit entry: {path}")
    except (OSError, AuditError) as exc:
        print(f"Could not write report or audit log: {exc}", file=sys.stderr)
        return 1
    print()
    print(format_editing_report(report))
    return 0


def _interactive(session: ReviewSession) -> ReviewSession:
    for index in range(len(session)):
        if not session.items[index].pending:
            continue
        print()
        print(session.render(index))
        while True:
            choice = input("Accept [a], reject [r], keep [k], quit [q]? ").strip().lower()
            if choice == "a":
                session = session.accept(index)
                break
            if choice == "r":
                session = session.reject(index)
                break
            if choice == "k":
                break
            if choice == "q":
                return session
            print("Please enter a, r, k, or q.")
    return session


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="review", description=__doc__)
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
    parser.add_argument("--output", type=Path, help="Destination DOCX for accepted edits.")
    parser.add_argument("--overwrite", action="store_true", help="Replace an existing output.")
    parser.add_argument(
        "--accept",
        action="append",
        type=int,
        default=[],
        metavar="N",
        help="Accept a displayed suggestion number (1-based; repeatable).",
    )
    parser.add_argument(
        "--reject",
        action="append",
        type=int,
        default=[],
        metavar="N",
        help="Reject a displayed suggestion number (1-based; repeatable).",
    )
    parser.add_argument("--accept-all", action="store_true")
    parser.add_argument("--reject-all", action="store_true")
    parser.add_argument("--interactive", action="store_true", help="Prompt per pending suggestion.")
    parser.add_argument("--report", type=Path, help="Write a JSON editing report to this path.")
    parser.add_argument("--audit", type=Path, help="Append this pass to a JSONL audit history.")
    parser.add_argument(
        "--report-text",
        action="store_true",
        help="Include manuscript text in the JSON report (redacted by default).",
    )
    parser.add_argument(
        "--audit-text",
        action="store_true",
        help="Include manuscript text in the audit entry (redacted by default).",
    )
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

    print(f"Mode: {result.mode.value}")
    print(f"Agents: {', '.join(result.agents)}")
    print(f"Suggestions: {len(session)}")
    if result.notes:
        print("Notes: " + "; ".join(result.notes))
    if result.compliance is not None:
        print()
        print(format_report(result.compliance))
    if result.integrity.issues:
        print()
        print("Integrity findings:")
        for issue in result.integrity.issues:
            block = f" [block {issue.block_index}]" if issue.block_index is not None else ""
            print(
                f"[{issue.severity.value.upper()}]{block} "
                f"{issue.code.value}: {issue.message}"
            )

    if not session.items:
        print("No suggestions to review.")
        return _write_report_artifacts(args, session, manuscript, result)

    print()
    print(session.render_all())
    print()

    if args.accept_all:
        session = session.accept_all()
    if args.reject_all:
        session = session.reject_all()
    for one_based in args.accept:
        if one_based < 1:
            parser.error("--accept values are 1-based suggestion numbers.")
        try:
            session = session.accept(one_based - 1)
        except (IndexError, ValueError) as exc:
            parser.error(str(exc))
    for one_based in args.reject:
        if one_based < 1:
            parser.error("--reject values are 1-based suggestion numbers.")
        try:
            session = session.reject(one_based - 1)
        except (IndexError, ValueError) as exc:
            parser.error(str(exc))

    if args.interactive:
        session = _interactive(session)

    summary = session.summary()
    print(
        f"Decisions: accepted={summary.accepted}, rejected={summary.rejected}, "
        f"pending={summary.pending}, flagged={summary.flagged}"
    )

    report_status = _write_report_artifacts(args, session, manuscript, result)
    if report_status != 0:
        return report_status

    if args.output is None:
        print("No --output specified; no file written.")
        return 0
    if summary.accepted == 0:
        print("No accepted suggestions; no file written.")
        return 0
    try:
        target = export_accepted(
            session,
            manuscript,
            args.output,
            overwrite=args.overwrite,
        )
    except Exception as exc:
        print(f"Could not export reviewed manuscript: {exc}", file=sys.stderr)
        return 1
    print(f"Wrote reviewed manuscript: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

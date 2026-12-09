"""Run Day 6 integrity and consistency checks on a DOCX manuscript.

Examples:
    python scripts/integrity_check.py manuscript.docx
    python scripts/integrity_check.py manuscript.docx --mode academic_polishing

The manuscript is read locally and never modified. Exit status is 1 when a
blocking integrity error is found.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from manumint.core.config import EditingMode, ManuMintConfig  # noqa: E402
from manumint.core.session import EditingSession  # noqa: E402
from manumint.integrity import IntegrityReport, check_document  # noqa: E402
from manumint.io import DocxManuscript  # noqa: E402


def _print_report(report: IntegrityReport) -> None:
    if not report.issues:
        print("No integrity or consistency issues found.")
        return
    for issue in report.issues:
        block = f" [block {issue.block_index}]" if issue.block_index is not None else ""
        print(f"[{issue.severity.value.upper()}]{block} {issue.code.value}: {issue.message}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="integrity_check", description=__doc__)
    parser.add_argument("source", type=Path, help="DOCX manuscript (read-only).")
    parser.add_argument(
        "--mode",
        choices=[EditingMode.PROOFREADING.value, EditingMode.ACADEMIC_POLISHING.value],
        help="Also propose edits and check suggestion-level integrity.",
    )
    args = parser.parse_args(argv)

    document = DocxManuscript(args.source).document
    if args.mode:
        config = ManuMintConfig(editing_mode=EditingMode(args.mode))
        result = EditingSession(config).propose(document)
        print(f"Suggestions: {len(result.suggestions)}")
        print(f"Suggestions blocked: {len(result.rejected)}")
        report = result.integrity
    else:
        report = check_document(document)

    _print_report(report)
    return 1 if report.blocking else 0


if __name__ == "__main__":
    raise SystemExit(main())

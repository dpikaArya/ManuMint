"""Check a DOCX manuscript against user-supplied journal guidelines.

Examples:
    python scripts/compliance_check.py manuscript.docx guidelines.txt
    python scripts/compliance_check.py manuscript.docx guidelines.docx

The guideline file and manuscript are read locally. The checklist contains only
requirements explicitly extracted from the supplied guideline. Exit status is 1
when a checkable requirement fails.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from manumint.compliance import (  # noqa: E402
    GuidelineError,
    build_checklist,
    format_report,
    parse_guideline_file,
)
from manumint.io import DocxManuscript  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="compliance_check", description=__doc__)
    parser.add_argument("source", type=Path, help="DOCX manuscript (read-only).")
    parser.add_argument("guideline", type=Path, help="Local guideline .txt/.md/.docx file.")
    args = parser.parse_args(argv)

    try:
        requirements = parse_guideline_file(args.guideline)
    except GuidelineError as exc:
        parser.error(str(exc))

    document = DocxManuscript(args.source).document
    report = build_checklist(document, requirements, source=str(args.guideline))
    print(format_report(report))
    return 1 if report.failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

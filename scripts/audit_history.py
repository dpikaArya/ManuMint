"""Inspect a local JSONL audit history of editing passes.

Examples:
    python scripts/audit_history.py .manumint/audit.jsonl
    python scripts/audit_history.py .manumint/audit.jsonl --last 3
    python scripts/audit_history.py .manumint/audit.jsonl --json

The audit log is local only. Reports store suggestion hashes and lengths by
default; text appears only when a pass was recorded with ``--include-text``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from manumint.reporting import AuditError, AuditLog, format_editing_report  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="audit_history", description=__doc__)
    parser.add_argument("audit", type=Path, help="JSONL audit history file.")
    parser.add_argument("--last", type=int, metavar="N", help="Only show the last N entries.")
    parser.add_argument("--json", action="store_true", help="Print the raw JSON array.")
    args = parser.parse_args(argv)

    try:
        reports = AuditLog(args.audit).read()
    except AuditError as exc:
        print(f"Audit error: {exc}", file=sys.stderr)
        return 2

    if args.last is not None:
        if args.last < 1:
            parser.error("--last must be at least 1.")
        reports = reports[-args.last :]

    if args.json:
        print(json.dumps([report.as_dict() for report in reports], ensure_ascii=False, indent=2))
        return 0

    if not reports:
        print("No audit entries.")
        return 0

    for number, report in enumerate(reports, start=1):
        if number > 1:
            print()
        print(f"=== Entry {number}/{len(reports)} ===")
        print(format_editing_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

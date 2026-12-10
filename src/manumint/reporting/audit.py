"""Local, append-only audit history stored as JSON Lines.

The audit log lives on the local filesystem only. By default reports omit
suggestion text and keep SHA-256 hashes, so the trail is verifiable without
storing manuscript prose at rest.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from pathlib import Path

from manumint.reporting.models import REPORT_SCHEMA, EditingReport


class AuditError(RuntimeError):
    """Raised when an audit log cannot be written or read."""


class AuditLog:
    """Append editing reports to a local JSONL history and read them back."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def append(self, report: EditingReport) -> Path:
        """Append one report as a JSON line and return the log path."""
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            line = json.dumps(report.as_dict(), ensure_ascii=False, sort_keys=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
                handle.flush()
                os.fsync(handle.fileno())
        except OSError as exc:
            raise AuditError(f"Could not write audit log: {self.path}") from exc
        return self.path

    def read(self) -> tuple[EditingReport, ...]:
        """Read every stored report, preserving order."""
        if not self.path.exists():
            return ()
        reports: list[EditingReport] = []
        try:
            with self.path.open("r", encoding="utf-8") as handle:
                for number, line in enumerate(handle, start=1):
                    if not line.strip():
                        continue
                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise AuditError(
                            f"Invalid JSON in audit log {self.path} at line {number}."
                        ) from exc
                    if not isinstance(data, dict):
                        raise AuditError(
                            f"Invalid audit record in {self.path} at line {number}."
                        )
                    if data.get("schema") != REPORT_SCHEMA:
                        raise AuditError(
                            f"Unsupported audit schema in {self.path} at line {number}."
                        )
                    reports.append(EditingReport.from_dict(data))
        except OSError as exc:
            raise AuditError(f"Could not read audit log: {self.path}") from exc
        return tuple(reports)

    def __len__(self) -> int:
        return len(self.read())

    def __iter__(self) -> Iterator[EditingReport]:
        return iter(self.read())

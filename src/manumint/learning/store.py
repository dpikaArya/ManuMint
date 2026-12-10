"""Local learning store for user feedback on suggestions.

Stores only suggestion-level decisions (not full pasted passages) to adapt
future preferences. All data stays in the local workspace.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from manumint.core.models import ReviewDecision


@dataclass(frozen=True)
class FeedbackRecord:
    """One user decision about a suggestion."""

    created_at: str
    decision: str  # accepted | rejected | modified
    kind: str
    reason: str
    original: str
    proposed: str
    final_text: str
    source: str  # quick_text | document


class LearningStore:
    """SQLite-backed local feedback store.

    Only suggestion-level data is stored. Full manuscripts/passages are not stored.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.path))
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    original TEXT NOT NULL,
                    proposed TEXT NOT NULL,
                    final_text TEXT NOT NULL,
                    source TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_feedback_reason ON feedback(reason, decision)"
            )
            conn.commit()

    @property
    def enabled(self) -> bool:
        return True

    def record(self, record: FeedbackRecord) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO feedback
                (created_at, decision, kind, reason, original, proposed, final_text, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.created_at,
                    record.decision,
                    record.kind,
                    record.reason,
                    record.original,
                    record.proposed,
                    record.final_text,
                    record.source,
                ),
            )
            conn.commit()

    def record_decision(
        self,
        *,
        decision: ReviewDecision | str,
        kind: str,
        reason: str,
        original: str,
        proposed: str,
        final_text: str | None = None,
        source: str = "quick_text",
    ) -> None:
        decision_value = decision.value if isinstance(decision, ReviewDecision) else str(decision)
        if decision_value == ReviewDecision.PENDING.value:
            return
        final = final_text if final_text is not None else (
            proposed if decision_value == ReviewDecision.ACCEPTED.value else original
        )
        # classify modified: user accepted but changed text (handled by caller) or explicit
        stored_decision = decision_value
        if final_text is not None and final_text not in {original, proposed}:
            stored_decision = "modified"
        elif decision_value == ReviewDecision.ACCEPTED.value and final != proposed:
            stored_decision = "modified"
        elif decision_value == ReviewDecision.REJECTED.value:
            stored_decision = "rejected"
        else:
            stored_decision = (
                "accepted"
                if decision_value == ReviewDecision.ACCEPTED.value
                else decision_value
            )

        self.record(
            FeedbackRecord(
                created_at=datetime.now(UTC).isoformat(),
                decision=stored_decision,
                kind=kind,
                reason=reason,
                original=original,
                proposed=proposed,
                final_text=final,
                source=source,
            )
        )

    def is_suppressed(self, *, reason: str, original: str, proposed: str) -> bool:
        """Return True when user has consistently rejected this exact suggestion pattern."""
        key_reason = (reason or "").strip()
        key_original = (original or "").strip()
        key_proposed = (proposed or "").strip()
        if not key_reason:
            return False
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT decision, COUNT(*) as c
                FROM feedback
                WHERE reason = ? AND original = ? AND proposed = ?
                GROUP BY decision
                """,
                (key_reason, key_original, key_proposed),
            ).fetchall()
        counts = {row[0]: int(row[1]) for row in rows}
        rejected = counts.get("rejected", 0)
        accepted = counts.get("accepted", 0) + counts.get("modified", 0)
        # suppress only when clearly rejected and not accepted
        return rejected >= 2 and rejected > accepted

    def preferred_replacement(self, *, reason: str, original: str) -> str | None:
        """Return a user-preferred final text for a previously modified suggestion."""
        key_reason = (reason or "").strip()
        key_original = (original or "").strip()
        if not key_reason:
            return None
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT final_text, COUNT(*) as c
                FROM feedback
                WHERE reason = ? AND original = ? AND decision = 'modified'
                GROUP BY final_text
                ORDER BY c DESC, id DESC
                LIMIT 1
                """,
                (key_reason, key_original),
            ).fetchone()
        if row is None:
            return None
        final_text, count = row[0], int(row[1])
        if count < 1 or not final_text or final_text == key_original:
            return None
        return str(final_text)

    def stats(self) -> dict[str, Any]:
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]
            by_decision = {
                row[0]: int(row[1])
                for row in conn.execute(
                    "SELECT decision, COUNT(*) FROM feedback GROUP BY decision"
                ).fetchall()
            }
        return {
            "enabled": True,
            "path": str(self.path),
            "total": int(total),
            "accepted": by_decision.get("accepted", 0),
            "rejected": by_decision.get("rejected", 0),
            "modified": by_decision.get("modified", 0),
        }


def default_learning_store(root: Path) -> LearningStore:
    return LearningStore(root / "learning" / "feedback.db")

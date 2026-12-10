# ruff: noqa: E501
"""Local learning store for ManuMint.

Stores suggestion-level feedback and derived preferences locally in SQLite.
No manuscript text is sent anywhere. Full manuscripts/passages are not stored;
only suggestion context needed for learning (original/proposed/reason) is stored.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from manumint.core.models import ReviewDecision

SCHEMA_VERSION = "2"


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
    """SQLite-backed local feedback/learning store."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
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
                );
                CREATE INDEX IF NOT EXISTS idx_feedback_reason ON feedback(reason, decision);

                CREATE TABLE IF NOT EXISTS author_preferences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT NOT NULL UNIQUE,
                    value TEXT NOT NULL,
                    confidence REAL NOT NULL DEFAULT 0.0,
                    evidence_count INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS accepted_corrections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    original TEXT NOT NULL,
                    proposed TEXT NOT NULL,
                    source TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS rejected_corrections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    original TEXT NOT NULL,
                    proposed TEXT NOT NULL,
                    source TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS modified_suggestions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    original TEXT NOT NULL,
                    proposed TEXT NOT NULL,
                    final_text TEXT NOT NULL,
                    source TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS recurring_error_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pattern_key TEXT NOT NULL UNIQUE,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    examples TEXT NOT NULL,
                    occurrences INTEGER NOT NULL DEFAULT 0,
                    accepted INTEGER NOT NULL DEFAULT 0,
                    rejected INTEGER NOT NULL DEFAULT 0,
                    modified INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'observed', -- observed|candidate|promoted|rejected
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS terminology_preferences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_term TEXT NOT NULL,
                    target_term TEXT NOT NULL,
                    scope TEXT NOT NULL DEFAULT 'author',
                    evidence_count INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL,
                    UNIQUE(source_term, target_term, scope)
                );

                CREATE TABLE IF NOT EXISTS journal_language_preferences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_name TEXT NOT NULL,
                    source_term TEXT NOT NULL,
                    target_term TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(profile_name, source_term)
                );

                CREATE TABLE IF NOT EXISTS learning_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    details TEXT NOT NULL DEFAULT '{}'
                );

                CREATE TABLE IF NOT EXISTS model_configuration_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    version TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    active INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS benchmark_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    version TEXT NOT NULL,
                    total INTEGER NOT NULL,
                    passed INTEGER NOT NULL,
                    accuracy REAL NOT NULL,
                    false_positives INTEGER NOT NULL,
                    false_negatives INTEGER NOT NULL,
                    preserved INTEGER NOT NULL,
                    details_json TEXT NOT NULL DEFAULT '{}'
                );
                """
            )
            conn.commit()
            self._ensure_meta(conn)

    def _ensure_meta(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT OR IGNORE INTO meta(key, value) VALUES('schema_version', ?)",
            (SCHEMA_VERSION,),
        )
        # record initial config version if missing
        row = conn.execute(
            "SELECT COUNT(*) AS c FROM model_configuration_history"
        ).fetchone()
        if int(row["c"]) == 0:
            now = datetime.now(UTC).isoformat()
            conn.execute(
                """
                INSERT INTO model_configuration_history(created_at, version, config_json, notes, active)
                VALUES(?, ?, ?, ?, 1)
                """,
                (
                    now,
                    "rules-v1",
                    json.dumps({"rules": "proofreading/polishing/journal", "learning": "v2"}),
                    "Initial stable configuration",
                ),
            )
            conn.execute(
                "INSERT INTO learning_history(created_at, event_type, summary, details) VALUES(?,?,?,?)",
                (now, "init", "Learning database initialized", json.dumps({"schema": SCHEMA_VERSION})),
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

        rec = FeedbackRecord(
            created_at=datetime.now(UTC).isoformat(),
            decision=stored_decision,
            kind=kind,
            reason=reason,
            original=original,
            proposed=proposed,
            final_text=final,
            source=source,
        )
        self.record(rec)
        self._record_structured(rec)
        self._update_patterns(rec)
        self._update_preferences(rec)

    def _record_structured(self, rec: FeedbackRecord) -> None:
        table = {
            "accepted": "accepted_corrections",
            "rejected": "rejected_corrections",
            "modified": "modified_suggestions",
        }.get(rec.decision)
        if table is None:
            return
        with self._connect() as conn:
            if table == "modified_suggestions":
                conn.execute(
                    """INSERT INTO modified_suggestions
                    (created_at, kind, reason, original, proposed, final_text, source)
                    VALUES(?,?,?,?,?,?,?)""",
                    (rec.created_at, rec.kind, rec.reason, rec.original, rec.proposed, rec.final_text, rec.source),
                )
            else:
                conn.execute(
                    f"""INSERT INTO {table}
                    (created_at, kind, reason, original, proposed, source)
                    VALUES(?,?,?,?,?,?)""",
                    (rec.created_at, rec.kind, rec.reason, rec.original, rec.proposed, rec.source),
                )
            conn.execute(
                "INSERT INTO learning_history(created_at, event_type, summary, details) VALUES(?,?,?,?)",
                (
                    rec.created_at,
                    "feedback",
                    f"{rec.decision} suggestion ({rec.kind})",
                    json.dumps({"kind": rec.kind, "reason": rec.reason, "source": rec.source}),
                ),
            )
            conn.commit()

    def _pattern_key(self, rec: FeedbackRecord) -> str:
        # key by reason/category, not by full text, to avoid learning from one-off content
        reason = (rec.reason or "").strip().lower()
        kind = (rec.kind or "").strip().lower()
        return f"{kind}::{reason}"[:300]

    def _update_patterns(self, rec: FeedbackRecord) -> None:
        key = self._pattern_key(rec)
        if not key or key == "::":
            return
        now = rec.created_at
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM recurring_error_patterns WHERE pattern_key=?",
                (key,),
            ).fetchone()
            accepted = 1 if rec.decision == "accepted" else 0
            rejected = 1 if rec.decision == "rejected" else 0
            modified = 1 if rec.decision == "modified" else 0
            if row is None:
                conn.execute(
                    """INSERT INTO recurring_error_patterns
                    (pattern_key, category, description, examples, occurrences, accepted, rejected, modified, status, updated_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (
                        key,
                        rec.kind or "general",
                        rec.reason or rec.kind or "pattern",
                        json.dumps([{"original": rec.original[:120], "proposed": rec.proposed[:120]}]),
                        1,
                        accepted,
                        rejected,
                        modified,
                        "observed",
                        now,
                    ),
                )
            else:
                examples = []
                try:
                    examples = json.loads(row["examples"])
                except Exception:
                    examples = []
                ex = {"original": rec.original[:120], "proposed": rec.proposed[:120]}
                if ex not in examples:
                    examples = (examples + [ex])[-5:]
                new_occ = int(row["occurrences"]) + 1
                new_acc = int(row["accepted"]) + accepted
                new_rej = int(row["rejected"]) + rejected
                new_mod = int(row["modified"]) + modified
                status = row["status"]
                # Promotion gating: never auto-promote to active code rule.
                # Mark as candidate only with enough evidence and acceptance outweighing rejection.
                if status == "observed" and new_occ >= 5 and new_acc >= 3 and new_acc > new_rej:
                    status = "candidate"
                if status == "candidate" and new_rej > new_acc:
                    status = "observed"
                conn.execute(
                    """UPDATE recurring_error_patterns
                    SET occurrences=?, accepted=?, rejected=?, modified=?, examples=?, status=?, updated_at=?
                    WHERE pattern_key=?""",
                    (new_occ, new_acc, new_rej, new_mod, json.dumps(examples), status, now, key),
                )
            conn.commit()

    def _update_preferences(self, rec: FeedbackRecord) -> None:
        # Learn only conservative preferences.
        now = rec.created_at
        with self._connect() as conn:
            # rejection preference: avoid this exact suggestion pattern
            if rec.decision == "rejected":
                self._upsert_pref(
                    conn,
                    key=f"reject::{self._pattern_key(rec)}::{rec.original.lower()[:120]}::{rec.proposed.lower()[:120]}",
                    value="reject",
                    delta=1,
                    notes="User rejected this suggestion repeatedly; may be suppressed.",
                    now=now,
                )
            # accepted replacement preference
            if rec.decision in {"accepted", "modified"}:
                final = rec.final_text.strip()
                if final and final.lower() != rec.original.lower():
                    self._upsert_pref(
                        conn,
                        key=f"prefer::{self._pattern_key(rec)}::{rec.original.lower()[:120]}",
                        value=final[:200],
                        delta=1,
                        notes="User accepted/modified toward this form.",
                        now=now,
                    )
            # terminology preference for compliance-like replacements
            if rec.kind.lower() in {"compliance", "journal", "terminology", "consistency"} and rec.decision in {"accepted", "modified"}:
                conn.execute(
                    """INSERT INTO terminology_preferences(source_term, target_term, scope, evidence_count, updated_at)
                    VALUES(?,?,?,?,?)
                    ON CONFLICT(source_term, target_term, scope)
                    DO UPDATE SET evidence_count=evidence_count+1, updated_at=excluded.updated_at""",
                    (rec.original[:120], rec.final_text[:120], "author", 1, now),
                )
            conn.commit()

    def _upsert_pref(self, conn: sqlite3.Connection, *, key: str, value: str, delta: int, notes: str, now: str) -> None:
        row = conn.execute("SELECT evidence_count FROM author_preferences WHERE key=?", (key,)).fetchone()
        if row is None:
            conn.execute(
                """INSERT INTO author_preferences(key, value, confidence, evidence_count, updated_at, notes)
                VALUES(?,?,?,?,?,?)""",
                (key[:500], value, min(0.99, delta / 5.0), delta, now, notes),
            )
        else:
            count = int(row["evidence_count"]) + delta
            conn.execute(
                """UPDATE author_preferences SET value=?, confidence=?, evidence_count=?, updated_at=?, notes=?
                WHERE key=?""",
                (value, min(0.99, count / 5.0), count, now, notes, key[:500]),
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
        counts = {row["decision"]: int(row["c"]) for row in rows}
        rejected = counts.get("rejected", 0)
        accepted = counts.get("accepted", 0) + counts.get("modified", 0)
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
        final_text, count = row["final_text"], int(row["c"])
        if count < 1 or not final_text or final_text == key_original:
            return None
        return str(final_text)

    def stats(self) -> dict[str, Any]:
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) AS c FROM feedback").fetchone()["c"]
            by_decision = {
                row["decision"]: int(row["c"])
                for row in conn.execute(
                    "SELECT decision, COUNT(*) AS c FROM feedback GROUP BY decision"
                ).fetchall()
            }
            patterns = conn.execute("SELECT COUNT(*) AS c FROM recurring_error_patterns").fetchone()["c"]
            prefs = conn.execute("SELECT COUNT(*) AS c FROM author_preferences").fetchone()["c"]
        return {
            "enabled": True,
            "path": str(self.path),
            "total": int(total),
            "accepted": by_decision.get("accepted", 0),
            "rejected": by_decision.get("rejected", 0),
            "modified": by_decision.get("modified", 0),
            "patterns": int(patterns),
            "preferences": int(prefs),
        }

    # ---------- Intelligence Centre queries ----------

    def list_author_preferences(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT key, value, confidence, evidence_count, updated_at, notes
                FROM author_preferences ORDER BY updated_at DESC, evidence_count DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_recurring_patterns(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT pattern_key, category, description, occurrences, accepted, rejected, modified, status, updated_at
                FROM recurring_error_patterns ORDER BY occurrences DESC, updated_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_recent_feedback(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT id, created_at, decision, kind, reason, original, proposed, final_text, source
                FROM feedback ORDER BY id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_learning_history(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT id, created_at, event_type, summary, details
                FROM learning_history ORDER BY id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_benchmark_results(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT id, created_at, version, total, passed, accuracy, false_positives, false_negatives, preserved, details_json
                FROM benchmark_results ORDER BY id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def active_config_version(self) -> str:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT version FROM model_configuration_history WHERE active=1 ORDER BY id DESC LIMIT 1"
            ).fetchone()
        return str(row["version"]) if row else "rules-v1"

    def record_benchmark(self, report: Any, version: str | None = None) -> None:
        now = datetime.now(UTC).isoformat()
        ver = version or self.active_config_version()
        details = {
            "passed": getattr(report, "passed", 0),
            "total": getattr(report, "total", 0),
            "accuracy": getattr(report, "accuracy", 0.0),
        }
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO benchmark_results
                (created_at, version, total, passed, accuracy, false_positives, false_negatives, preserved, details_json)
                VALUES(?,?,?,?,?,?,?,?,?)""",
                (
                    now,
                    ver,
                    int(getattr(report, "total", 0)),
                    int(getattr(report, "passed", 0)),
                    float(getattr(report, "accuracy", 0.0)),
                    int(getattr(report, "false_positives", 0)),
                    int(getattr(report, "false_negatives", 0)),
                    int(getattr(report, "preserved", 0)),
                    json.dumps(details),
                ),
            )
            conn.execute(
                "INSERT INTO learning_history(created_at,event_type,summary,details) VALUES(?,?,?,?)",
                (now, "benchmark", f"Benchmark recorded: {details['passed']}/{details['total']}", json.dumps(details)),
            )
            conn.commit()

    def delete_feedback(self, feedback_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM feedback WHERE id=?", (int(feedback_id),))
            conn.commit()
            return cur.rowcount > 0

    def delete_preference(self, key: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM author_preferences WHERE key=?", (key,))
            conn.commit()
            return cur.rowcount > 0

    def reset_learning(self) -> None:
        with self._connect() as conn:
            for table in (
                "feedback",
                "author_preferences",
                "accepted_corrections",
                "rejected_corrections",
                "modified_suggestions",
                "recurring_error_patterns",
                "terminology_preferences",
                "journal_language_preferences",
                "learning_history",
                "benchmark_results",
            ):
                conn.execute(f"DELETE FROM {table}")
            conn.commit()
            self._ensure_meta(conn)

    def export_profile(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "exported_at": datetime.now(UTC).isoformat(),
            "stats": self.stats(),
            "author_preferences": self.list_author_preferences(limit=1000),
            "recurring_error_patterns": self.list_recurring_patterns(limit=1000),
            "terminology_preferences": self.list_terminology_preferences(limit=1000),
            "journal_language_preferences": self.list_journal_language_preferences(limit=1000),
            "benchmark_results": self.list_benchmark_results(limit=100),
            "active_config_version": self.active_config_version(),
        }

    def list_terminology_preferences(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT source_term, target_term, scope, evidence_count, updated_at
                FROM terminology_preferences ORDER BY evidence_count DESC, updated_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_journal_language_preferences(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT profile_name, source_term, target_term, updated_at
                FROM journal_language_preferences ORDER BY updated_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def backup_to(self, target: Path) -> Path:
        target.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.commit()
        # simple file copy of sqlite db
        import shutil
        shutil.copy2(self.path, target)
        return target


def default_learning_store(root: Path) -> LearningStore:
    return LearningStore(root / "learning" / "feedback.db")

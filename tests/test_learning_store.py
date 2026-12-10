# ruff: noqa: E501
from pathlib import Path

from manumint.learning.store import LearningStore


def test_learning_store_records_and_lists(tmp_path: Path) -> None:
    store = LearningStore(tmp_path / "learning.db")
    store.record_decision(
        decision="accepted", kind="grammar", reason="Spelling: teh->the",
        original="teh", proposed="the", source="quick_text"
    )
    store.record_decision(
        decision="rejected", kind="grammar", reason="Spelling: teh->the",
        original="teh", proposed="the", source="quick_text"
    )
    stats = store.stats()
    assert stats["total"] == 2
    assert stats["accepted"] == 1
    assert stats["rejected"] == 1
    assert len(store.list_recent_feedback()) == 2
    assert len(store.list_learning_history()) >= 2


def test_learning_store_reset_and_export(tmp_path: Path) -> None:
    store = LearningStore(tmp_path / "learning.db")
    store.record_decision(
        decision="accepted", kind="grammar", reason="x", original="a", proposed="b", source="document"
    )
    exported = store.export_profile()
    assert exported["stats"]["total"] == 1
    store.reset_learning()
    assert store.stats()["total"] == 0


def test_learning_store_backup(tmp_path: Path) -> None:
    store = LearningStore(tmp_path / "learning.db")
    store.record_decision(
        decision="accepted", kind="grammar", reason="x", original="a", proposed="b", source="document"
    )
    target = tmp_path / "backup.db"
    store.backup_to(target)
    assert target.exists()
    assert target.stat().st_size > 0

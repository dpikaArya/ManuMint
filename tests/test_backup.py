"""Backup integrity tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from manumint.io.backup import (
    BackupError,
    create_backup,
    sha256_file,
    verify_backup,
)


def _write(path: Path, data: bytes) -> Path:
    path.write_bytes(data)
    return path


def test_create_backup_is_byte_identical(tmp_path: Path) -> None:
    source = _write(tmp_path / "manuscript.docx", b"original-bytes")
    record = create_backup(source)

    assert record.destination.is_file()
    assert record.destination.parent.name == "manumint_backups"
    assert record.sha256 == sha256_file(source)
    assert record.size_bytes == len(b"original-bytes")
    assert verify_backup(source, record.destination) is True


def test_backup_in_custom_directory(tmp_path: Path) -> None:
    source = _write(tmp_path / "manuscript.docx", b"data")
    target_dir = tmp_path / "safe"
    record = create_backup(source, target_dir)

    assert record.destination.parent == target_dir
    assert verify_backup(source, record.destination) is True


def test_backup_detects_divergence(tmp_path: Path) -> None:
    source = _write(tmp_path / "manuscript.docx", b"original")
    record = create_backup(source)

    source.write_bytes(b"changed-after-backup")

    assert verify_backup(source, record.destination) is False


def test_backup_missing_source_raises(tmp_path: Path) -> None:
    with pytest.raises(BackupError):
        create_backup(tmp_path / "missing.docx")

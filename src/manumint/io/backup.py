"""Safe, verifiable backups of original manuscripts.

Backups are created before any editing and verified by content hash so the
original bytes can always be recovered.
"""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

DEFAULT_BACKUP_DIRNAME = "manumint_backups"
_HASH_CHUNK = 1 << 20


class BackupError(Exception):
    """Raised when a backup cannot be created or verified."""


@dataclass(frozen=True)
class BackupRecord:
    """Metadata for a verified backup."""

    source: Path
    destination: Path
    sha256: str
    size_bytes: int
    created_at: str


def sha256_file(path: str | Path) -> str:
    """Return the SHA-256 hex digest of a file's contents."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(_HASH_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_backup(source: str | Path, backup: str | Path) -> bool:
    """Return True when the backup is byte-identical to the source."""
    source_path = Path(source)
    backup_path = Path(backup)
    if not source_path.is_file() or not backup_path.is_file():
        return False
    return sha256_file(source_path) == sha256_file(backup_path)


def create_backup(source: str | Path, backup_dir: str | Path | None = None) -> BackupRecord:
    """Copy ``source`` into a timestamped, hash-verified backup.

    The backup directory defaults to ``manumint_backups`` next to the source.
    The original file is never modified.
    """
    source_path = Path(source)
    if not source_path.is_file():
        raise BackupError(f"Source file not found: {source_path}")

    destination_dir = (
        Path(backup_dir) if backup_dir is not None else source_path.parent / DEFAULT_BACKUP_DIRNAME
    )
    destination_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    destination = destination_dir / (
        f"{source_path.stem}_backup_{timestamp}_{uuid4().hex[:8]}{source_path.suffix}"
    )

    try:
        shutil.copy2(source_path, destination)
    except OSError as exc:
        raise BackupError(f"Could not create backup for {source_path}") from exc

    source_hash = sha256_file(source_path)
    if sha256_file(destination) != source_hash:
        destination.unlink(missing_ok=True)
        raise BackupError(f"Backup verification failed for {source_path}")

    return BackupRecord(
        source=source_path,
        destination=destination,
        sha256=source_hash,
        size_bytes=source_path.stat().st_size,
        created_at=datetime.now(UTC).isoformat(),
    )

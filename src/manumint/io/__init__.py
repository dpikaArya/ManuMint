"""Document ingestion, preservation, and export."""

from manumint.io.backup import (
    BackupError,
    BackupRecord,
    create_backup,
    sha256_file,
    verify_backup,
)
from manumint.io.docx import (
    DocumentExportError,
    DocumentIngestError,
    DocumentIOError,
    DocxManuscript,
    ingest_docx,
    table_to_text,
)

__all__ = [
    "BackupError",
    "BackupRecord",
    "DocxManuscript",
    "DocumentExportError",
    "DocumentIngestError",
    "DocumentIOError",
    "create_backup",
    "ingest_docx",
    "sha256_file",
    "table_to_text",
    "verify_backup",
]

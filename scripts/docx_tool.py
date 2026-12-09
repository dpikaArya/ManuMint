"""Local DOCX inspection and round-trip utility for ManuMint.

Usage:
    python scripts/docx_tool.py inspect manuscript.docx
    python scripts/docx_tool.py roundtrip manuscript.docx output.docx

All processing stays on this machine.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from manumint.io import DocxManuscript, create_backup, ingest_docx  # noqa: E402


def inspect(path: Path) -> int:
    document = ingest_docx(path)
    counts = Counter(block.kind.value for block in document.blocks)
    print(f"File: {path}")
    print(f"Blocks: {len(document.blocks)}")
    for kind, count in sorted(counts.items()):
        print(f"  {kind}: {count}")
    print("---")
    for block in document.blocks:
        style = f" [{block.style_name}]" if block.style_name else ""
        preview = block.text.replace("\n", " / ")[:100]
        print(f"{block.index:3d} {block.kind.value:10s}{style}: {preview}")
    return 0


def roundtrip(source: Path, destination: Path) -> int:
    record = create_backup(source)
    print(f"Backup: {record.destination}")
    manuscript = DocxManuscript(source)
    output = manuscript.export(destination)
    print(f"Round-trip export: {output}")
    print(f"Blocks preserved: {len(manuscript.document.blocks)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="docx_tool", description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser("inspect", help="List extracted blocks.")
    inspect_parser.add_argument("source", type=Path)

    roundtrip_parser = subparsers.add_parser(
        "roundtrip", help="Back up and export a preserved copy."
    )
    roundtrip_parser.add_argument("source", type=Path)
    roundtrip_parser.add_argument("destination", type=Path)

    args = parser.parse_args(argv)
    if args.command == "inspect":
        return inspect(args.source)
    return roundtrip(args.source, args.destination)


if __name__ == "__main__":
    raise SystemExit(main())

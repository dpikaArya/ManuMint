"""Minimal command-line entry point for ManuMint."""

from __future__ import annotations

import argparse

from manumint import __version__
from manumint.core.config import EditingMode, ManuMintConfig


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="manumint",
        description="Local manuscript language improvement.",
    )
    parser.add_argument("--version", action="store_true", help="Print version and exit.")
    parser.add_argument(
        "--mode",
        choices=[mode.value for mode in EditingMode],
        default=EditingMode.PROOFREADING.value,
        help="Editing mode (default: proofreading).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the CLI. Day 1 exposes version and configuration only."""
    args = build_parser().parse_args(argv)
    if args.version:
        print(f"ManuMint {__version__}")
        return 0

    config = ManuMintConfig(editing_mode=EditingMode(args.mode))
    print(f"ManuMint {__version__}")
    print(f"Editing mode: {config.editing_mode.value}")
    print("Privacy: local-only processing; no network access for manuscript content.")
    print("Status: full local pipeline available (editing, integrity, compliance, review,")
    print("        reporting, evaluation). See README for scripts and usage.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Run a local proofreading/polishing session on a DOCX and print suggestions.

Usage:
    python scripts/proofread.py manuscript.docx --mode proofreading
    python scripts/proofread.py manuscript.docx --mode academic_polishing
    python scripts/proofread.py manuscript.docx --mode journal_specific \
        --journal-term trend=pattern --journal-term utilized=used

Suggestions are printed only; the source file is never modified. All processing
stays on this machine.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from manumint.agents.journal import JournalProfile  # noqa: E402
from manumint.core.config import EditingMode, ManuMintConfig  # noqa: E402
from manumint.core.session import EditingSession  # noqa: E402
from manumint.io import DocxManuscript  # noqa: E402
from manumint.utils import format_before_after  # noqa: E402


def _parse_terms(values: list[str]) -> dict[str, str]:
    terms: dict[str, str] = {}
    for value in values:
        if "=" not in value:
            raise argparse.ArgumentTypeError(f"Expected SOURCE=TARGET, got: {value}")
        source, target = value.split("=", 1)
        terms[source] = target
    return terms


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="proofread", description=__doc__)
    parser.add_argument("source", type=Path, help="DOCX manuscript (read-only).")
    parser.add_argument(
        "--mode",
        choices=[mode.value for mode in EditingMode],
        default=EditingMode.PROOFREADING.value,
    )
    parser.add_argument(
        "--journal-term",
        action="append",
        default=[],
        metavar="SOURCE=TARGET",
        help="User-supplied preferred terminology (journal_specific mode).",
    )
    args = parser.parse_args(argv)

    try:
        config = ManuMintConfig(editing_mode=EditingMode(args.mode))
    except ValueError as exc:
        parser.error(str(exc))

    profile = None
    if args.mode == EditingMode.JOURNAL_SPECIFIC.value:
        terms = _parse_terms(args.journal_term)
        if not terms:
            parser.error(
                "journal_specific mode requires at least one --journal-term SOURCE=TARGET."
            )
        profile = JournalProfile(preferred_terms=terms)

    session = EditingSession(config, journal_profile=profile)
    document = DocxManuscript(args.source).document
    result = session.propose(document)

    print(f"Mode: {result.mode.value}")
    print(f"Agents: {', '.join(result.agents)}")
    print(f"Suggestions: {len(result.suggestions)}")
    print("---")
    for suggestion in result.suggestions:
        print(f"Block {suggestion.block_index} | {suggestion.kind.value} | {suggestion.agent}")
        print(f"Reason: {suggestion.reason}")
        print(format_before_after(suggestion.original, suggestion.proposed))
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

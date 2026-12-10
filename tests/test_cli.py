"""Tests for the CLI entry point."""

from __future__ import annotations

from manumint import __version__
from manumint.cli import main


def test_version_flag(capsys) -> None:
    assert main(["--version"]) == 0
    assert __version__ in capsys.readouterr().out


def test_default_run_states_local_privacy(capsys) -> None:
    assert main([]) == 0
    out = capsys.readouterr().out
    assert "local-only" in out.lower()
    assert "proofreading" in out.lower()


def test_mode_flag(capsys) -> None:
    assert main(["--mode", "academic_polishing"]) == 0
    assert "academic_polishing" in capsys.readouterr().out

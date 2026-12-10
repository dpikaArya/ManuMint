"""Independent smoke tests for the Streamlit interface using AppTest."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def _app(monkeypatch, tmp_path: Path) -> AppTest:
    monkeypatch.setenv("MANUMINT_UI_ROOT", str(tmp_path / "ui"))
    at = AppTest.from_file(str(APP), default_timeout=20)
    return at.run()


def test_app_starts_with_five_sections(monkeypatch, tmp_path: Path) -> None:
    at = _app(monkeypatch, tmp_path)
    assert not at.exception
    assert at.title[0].value == "ManuMint"
    options = list(at.radio(key="nav").options)
    assert options == [
        "New Manuscript",
        "Manuscript Editor",
        "Journal Guidelines",
        "Quality Assessment",
        "Reports & History",
    ]
    assert at.header[0].value == "New Manuscript"


def test_every_section_renders_without_exception(monkeypatch, tmp_path: Path) -> None:
    at = _app(monkeypatch, tmp_path)
    for section in (
        "Manuscript Editor",
        "Journal Guidelines",
        "Quality Assessment",
        "Reports & History",
    ):
        at.radio(key="nav").set_value(section).run()
        assert not at.exception
        assert at.header[0].value == section


def test_privacy_statement_is_visible(monkeypatch, tmp_path: Path) -> None:
    at = _app(monkeypatch, tmp_path)
    captions = " ".join(item.value for item in at.caption)
    assert "Manuscripts stay on this computer" in captions
    assert "No cloud or external API" in captions


def test_local_benchmark_button_runs_offline(monkeypatch, tmp_path: Path) -> None:
    at = _app(monkeypatch, tmp_path)
    at.radio(key="nav").set_value("Quality Assessment").run()
    at.button(key="btn_benchmark").click().run()
    assert not at.exception
    metrics = " ".join(item.value for item in at.metric)
    assert "100%" in metrics

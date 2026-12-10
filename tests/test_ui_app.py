"""Independent smoke tests for the Streamlit interface using AppTest."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def _app(monkeypatch, tmp_path: Path) -> AppTest:
    monkeypatch.setenv("MANUMINT_UI_ROOT", str(tmp_path / "ui"))
    at = AppTest.from_file(str(APP), default_timeout=45)
    return at.run()


def test_home_shows_two_modes_prominently(monkeypatch, tmp_path: Path) -> None:
    at = _app(monkeypatch, tmp_path)
    assert not at.exception
    # Home is the first screen
    assert at.radio(key="nav").value == "Home"
    body = " ".join(m.value for m in at.markdown)
    assert "QUICK TEXT MODE" in body
    assert "DOCUMENT MODE" in body
    assert "Check grammar and improve text instantly." in body
    assert "Complete scientific manuscript evaluation." in body
    labels = [b.label for b in at.button]
    assert "Open Quick Text Mode" in labels
    assert "Open Document Mode" in labels


def test_quick_text_mode_navigates_from_home(monkeypatch, tmp_path: Path) -> None:
    at = _app(monkeypatch, tmp_path)
    at.button(key="home_quick_text").click().run()
    assert not at.exception
    assert at.radio(key="nav").value == "Quick Text"
    assert at.header[0].value == "Quick Text Grammar Checker"
    assert any(b.key == "qt_check" for b in at.button)
    assert any(b.key == "qt_clear" for b in at.button)


def test_document_mode_navigates_from_home(monkeypatch, tmp_path: Path) -> None:
    at = _app(monkeypatch, tmp_path)
    at.button(key="home_document").click().run()
    assert not at.exception
    assert at.radio(key="nav").value == "New Manuscript"
    assert at.header[0].value == "New Manuscript"


def test_every_section_renders_without_exception(monkeypatch, tmp_path: Path) -> None:
    at = _app(monkeypatch, tmp_path)
    for section in (
        "Home",
        "Quick Text",
        "New Manuscript",
        "Manuscript Editor",
        "Journal Guidelines",
        "Quality Assessment",
        "Reports & History",
    ):
        at = at.radio(key="nav").set_value(section).run(timeout=45)
        assert not at.exception


def test_privacy_statement_is_visible(monkeypatch, tmp_path: Path) -> None:
    at = _app(monkeypatch, tmp_path)
    captions = " ".join(item.value for item in at.caption)
    assert "stay on this computer" in captions.lower()
    assert "No cloud or external" in captions


def test_local_benchmark_button_runs_offline(monkeypatch, tmp_path: Path) -> None:
    at = _app(monkeypatch, tmp_path)
    at.radio(key="nav").set_value("Quality Assessment").run()
    at.button(key="btn_benchmark").click().run()
    assert not at.exception
    metrics = " ".join(item.value for item in at.metric)
    assert "100%" in metrics


def test_quick_text_check_accept_validate_flow(monkeypatch, tmp_path: Path) -> None:
    at = _app(monkeypatch, tmp_path)
    at.radio(key="nav").set_value("Quick Text").run()
    at.text_area(key="qt_text").input("teh results shows a clear trend.").run()
    at.button(key="qt_check").click().run()
    assert not at.exception
    labels = [b.label for b in at.button]
    assert "Accept all" in labels
    at.button(key="qt_accept_all").click().run()
    assert not at.exception
    at.button(key="qt_validate").click().run()
    assert not at.exception
    # validation metric should exist
    metric_labels = [m.label for m in at.metric]
    assert "Status" in metric_labels

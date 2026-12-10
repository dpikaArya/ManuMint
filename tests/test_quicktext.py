"""Tests for Quick Text mode service and learning integration."""

from __future__ import annotations

from pathlib import Path

from manumint.learning.store import LearningStore
from manumint.ui import quicktext, service


def test_analyze_empty_input_raises(tmp_path: Path) -> None:
    try:
        quicktext.analyze_quick_text("   ", quicktext.MODE_PROOFREADING, root=tmp_path)
        raise AssertionError("expected error")
    except service.UIServiceError:
        pass


def test_single_sentence_grammar_correction(tmp_path: Path) -> None:
    result = quicktext.analyze_quick_text(
        "teh results shows a clear trend.",
        quicktext.MODE_PROOFREADING,
        root=tmp_path,
        learning_enabled=False,
    )
    assert len(result.suggestions) >= 1
    corrected = quicktext.compute_corrected_text(quicktext.accept_all(result))
    assert "teh" not in corrected.lower().split()
    assert "The " in corrected or corrected.startswith("The")


def test_multiple_paragraphs_preserved(tmp_path: Path) -> None:
    text = "teh first paragraph has a error.\n\nThe second paragraph is fine."
    result = quicktext.analyze_quick_text(
        text,
        quicktext.MODE_PROOFREADING,
        root=tmp_path,
        learning_enabled=False,
    )
    corrected = quicktext.compute_corrected_text(quicktext.accept_all(result))
    # paragraph break preserved
    assert "\n\n" in corrected
    assert corrected.split("\n\n")[1].strip() == "The second paragraph is fine."


def test_long_scientific_passage_chunked(tmp_path: Path) -> None:
    para = "This study was conducted in order to analyze the results. " * 8
    text = (para + "\n\n" + para + "\n\n" + para).strip()
    assert len(text) > 500
    result = quicktext.analyze_quick_text(
        text,
        quicktext.MODE_POLISHING,
        root=tmp_path,
        learning_enabled=False,
    )
    # should not crash and should produce suggestions
    assert isinstance(result.suggestions, tuple)
    corrected = quicktext.compute_corrected_text(quicktext.accept_all(result))
    assert "in order to" not in corrected.lower()


def test_scientific_abbreviations_numbers_and_citations_preserved(tmp_path: Path) -> None:
    text = "We measured 25 samples at 37 C using PCR (Smith et al., 2020) and p < 0.05."
    result = quicktext.analyze_quick_text(
        text,
        quicktext.MODE_PROOFREADING,
        root=tmp_path,
        learning_enabled=False,
    )
    corrected = quicktext.compute_corrected_text(quicktext.accept_all(result))
    assert "25" in corrected
    assert "37" in corrected
    assert "PCR" in corrected
    assert "Smith" in corrected
    assert "2020" in corrected
    assert "0.05" in corrected


def test_unicode_and_special_characters_preserved(tmp_path: Path) -> None:
    text = "The temperature was 37 \u00b0C with \u03b1 = 0.05 and caf\u00e9 samples."
    result = quicktext.analyze_quick_text(
        text, quicktext.MODE_PROOFREADING, root=tmp_path, learning_enabled=False
    )
    corrected = quicktext.compute_corrected_text(quicktext.accept_all(result))
    assert "\u00b0C" in corrected
    assert "\u03b1" in corrected
    assert "caf\u00e9" in corrected


def test_accept_reject_and_reset(tmp_path: Path) -> None:
    result = quicktext.analyze_quick_text(
        "teh cat sat.",
        quicktext.MODE_PROOFREADING,
        root=tmp_path,
        learning_enabled=False,
    )
    assert len(result.suggestions) >= 1
    idx = result.suggestions[0].index
    accepted = quicktext.apply_decision(result, idx, "accepted")
    assert accepted.suggestions[0].decision == "accepted"
    rejected = quicktext.apply_decision(result, idx, "rejected")
    assert rejected.suggestions[0].decision == "rejected"
    reset = quicktext.reset_all(accepted)
    assert all(s.decision == "pending" for s in reset.suggestions)


def test_learning_store_records_and_suppresses(tmp_path: Path) -> None:
    root = tmp_path / "ui"
    root.mkdir()
    store = LearningStore(root / "learning" / "feedback.db")
    store.record_decision(
        decision="rejected",
        kind="Spelling",
        reason="Spelling: 'teh' -> 'the'",
        original="teh",
        proposed="the",
        source="quick_text",
    )
    store.record_decision(
        decision="rejected",
        kind="Spelling",
        reason="Spelling: 'teh' -> 'the'",
        original="teh",
        proposed="the",
        source="quick_text",
    )
    assert store.is_suppressed(reason="Spelling: 'teh' -> 'the'", original="teh", proposed="the")
    stats = store.stats()
    assert stats["rejected"] == 2
    assert stats["enabled"] is True


def test_learning_integration_suppresses_rejected_suggestion(tmp_path: Path) -> None:
    root = tmp_path / "ui"
    # first run gives suggestion
    r1 = quicktext.analyze_quick_text(
        "teh cat sat.",
        quicktext.MODE_PROOFREADING,
        root=root,
        learning_enabled=True,
    )
    assert len(r1.suggestions) >= 1
    # record rejection twice
    store = LearningStore(root / "learning" / "feedback.db")
    for _ in range(2):
        for s in r1.suggestions:
            store.record_decision(
                decision="rejected",
                kind=s.category,
                reason=s.reason,
                original=s.original,
                proposed=s.proposed,
                source="quick_text",
            )
    # second run should suppress
    r2 = quicktext.analyze_quick_text(
        "teh cat sat.",
        quicktext.MODE_PROOFREADING,
        root=root,
        learning_enabled=True,
    )
    # the specific rejected suggestion should be gone (may be others; but 'teh' was the main one)
    keys = [(s.reason, s.original, s.proposed) for s in r2.suggestions]
    for s in r1.suggestions:
        assert (s.reason, s.original, s.proposed) not in keys


def test_export_txt_and_docx_preserve_content(tmp_path: Path) -> None:
    text = "First paragraph.\n\nSecond paragraph with \u00b0C."
    txt = quicktext.export_text_as_txt(text)
    assert b"First paragraph." in txt
    assert b"\n\n" in txt
    assert "\u00b0C".encode("utf-8") in txt

    docx_bytes = quicktext.export_text_as_docx(text)
    out = tmp_path / "out.docx"
    out.write_bytes(docx_bytes)
    from docx import Document as WordDocument
    doc = WordDocument(str(out))
    paras = [p.text for p in doc.paragraphs]
    assert any("First paragraph." in p for p in paras)
    assert any("\u00b0C" in p for p in paras)


def test_final_validation_pass_and_fail(tmp_path: Path) -> None:
    # clean text
    clean = quicktext.QuickTextResult(
        original_text="The results show a clear trend.",
        mode_label=quicktext.MODE_PROOFREADING,
        suggestions=(),
        learning_enabled=False,
        learning_stats={"enabled": False, "total": 0, "accepted": 0, "rejected": 0, "modified": 0},
    )
    report = quicktext.make_validation_report(clean)
    assert report.status == "PASS"
    assert report.remaining_unresolved == 0

    # text with known error remaining (not accepted)
    bad = quicktext.analyze_quick_text(
        "teh results shows a clear trend.",
        quicktext.MODE_PROOFREADING,
        root=tmp_path,
        learning_enabled=False,
    )
    # reject all -> corrected still has errors
    bad = quicktext.reject_all(bad)
    report2 = quicktext.make_validation_report(bad)
    assert report2.status == "FAIL"
    assert report2.remaining_unresolved >= 1


def test_no_external_network_calls_in_quicktext_modules() -> None:
    # static guard: quicktext and learning store should not import network libs
    import inspect

    import manumint.learning.store as ls
    import manumint.ui.quicktext as qt
    for mod in (qt, ls):
        src = inspect.getsource(mod)
        assert "requests" not in src
        assert "httpx" not in src
        assert "urllib.request" not in src
        assert "socket" not in src

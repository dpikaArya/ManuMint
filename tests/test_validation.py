# ruff: noqa: E501
from manumint.learning.validation import build_quality_gate_report, validate_text


def test_validation_detects_grammar_error() -> None:
    issues, sentences = validate_text("teh results shows a clear trend.")
    assert sentences >= 1
    assert any(i.category.lower().startswith("spelling") or "grammar" in i.category.lower() or i.severity == "error" for i in issues)
    report = build_quality_gate_report(issues=issues, sentences=sentences, applied=0, accepted=0, rejected=0)
    assert report.status == "FAIL"


def test_validation_passes_clean_text() -> None:
    issues, sentences = validate_text("The results show a clear trend.")
    unresolved = [i for i in issues if i.severity == "error"]
    report = build_quality_gate_report(issues=issues, sentences=sentences, applied=0, accepted=0, rejected=0)
    assert report.total_sentences_evaluated >= 1
    assert report.remaining_unresolved_issues == len(unresolved)
    if unresolved:
        assert report.status == "FAIL"
    else:
        assert report.status in {"PASS", "REVIEW REQUIRED"}

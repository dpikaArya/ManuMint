import json
from pathlib import Path

from manumint.agents.proofreading import ProofreadingAgent
from manumint.evaluation.grammar_benchmark import run_grammar_benchmark


def test_benchmark_case_001_scores():
    report = run_grammar_benchmark("tests/fixtures/grammar/benchmark_case_001.json")
    assert report.total_expected == 20
    assert report.true_positives >= 14
    assert report.recall >= 0.7
    assert report.precision >= 0.8
    assert report.false_positives <= 2


def test_benchmark_case_001_no_hardcoded_detector():
    agent = ProofreadingAgent()
    cases = [
        ("She had went to the store.", "had gone"),
        ("The dogs was barking loudly.", "were"),
        ("Neither of the answers were correct.", "was"),
        ("Its raining outside.", "It's"),
        ("This is more important then that.", "than"),
        ("He gave the book to Sarah and I.", "me"),
        ("She is laying on the couch.", "lying"),
    ]
    fixed = 0
    for text, expected_fragment in cases:
        out = agent.review_text(text).text.lower()
        if expected_fragment.lower() in out:
            fixed += 1
    assert fixed >= 5


def test_benchmark_detects_comma_splice_however():
    agent = ProofreadingAgent()
    text = "The experiment failed, however the results were still useful."
    reasons = " ".join(agent.review_text(text).reasons).lower()
    assert "however" in reasons or "comma splice" in reasons


def test_no_false_positive_on_correct_sentences():
    agent = ProofreadingAgent()
    sentences = [
        "The results were consistent with previous studies.",
        "She went there to find the book.",
        "The director, whose office was on the third floor, arrived.",
        "It is worth the effort.",
        "There were fewer books than expected.",
        "She is laying the book on the table.",
        "I think it's worth it.",
        "They were lying on the beach.",
        "Neither of the answers was correct.",
        "He had written the report before the deadline.",
        "We measured 25 samples at 37 C and p < 0.05.",
    ]
    for s in sentences:
        r = agent.review_text(s)
        assert r.text == s, (s, r.reasons)


def test_benchmark_fixture_exists_and_has_required_categories():
    path = Path("tests/fixtures/grammar/benchmark_case_001.json")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    cats = {e["category"] for e in data["expected_errors"]}
    required = {
        "dangling_modifier","subject_verb_agreement","pronoun_case","their_there_confusion",
        "pronoun_verb_agreement","verb_form","nonstandard_word","its_its_confusion",
        "whos_whose_confusion","lay_lie_confusion","than_then_confusion","article_error",
        "countable_quantity"
    }
    missing = required - cats
    assert not missing, missing
    assert len(data["expected_errors"]) >= 14

def test_unseen_sentences_generalization():
    agent = ProofreadingAgent()
    cases = [
        ("He should of checked the references.", "should have"),
        ("They was late to the seminar.", "were"),
        ("She gave the results to him and I.", "me"),
        ("Its a beautiful day for an experiment.", "It's"),
        ("The data was collected carefully, however the analysis was flawed.", "however"),
        ("There was many errors in the draft.", "were"),
        ("I have went to the conference.", "gone"),
        ("The students was excited about the results.", "were"),
        ("This method is more reliable then the previous one.", "than"),
    ]
    fixed = 0
    for text, expected in cases:
        out = agent.review_text(text).text.lower()
        if expected.lower() in out.lower():
            fixed += 1
    assert fixed >= 7


def test_quicktext_mode_uses_same_engine():
    # integration: quicktext pipeline should apply proofreading agent corrections
    from manumint.ui import quicktext
    res = quicktext.analyze_quick_text("She had went to the store. Its raining.", "Proofreading")
    corrected = quicktext.compute_corrected_text(quicktext.accept_all(res))
    assert "had gone" in corrected.lower()
    assert "it's raining" in corrected.lower()


def test_quicktext_preserves_scientific_text():
    from manumint.ui import quicktext
    text = "We measured 25 samples at 37 C and p < 0.05 (Smith et al., 2020)."
    res = quicktext.analyze_quick_text(text, "Proofreading")
    corrected = quicktext.compute_corrected_text(res)
    assert "25" in corrected
    assert "37" in corrected
    assert "0.05" in corrected
    assert "Smith et al., 2020" in corrected

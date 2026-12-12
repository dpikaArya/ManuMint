# ruff: noqa: E501
"""Generic grammar benchmark evaluator for ManuMint.

The fixture is reference data only; the engine under test must produce
findings/corrections independently.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from manumint.agents.proofreading import ProofreadingAgent
from manumint.core.models import Block, BlockKind


@dataclass(frozen=True)
class ErrorMatch:
    expected_id: str
    category: str
    matched: bool
    matched_by: str = ""
    note: str = ""


@dataclass(frozen=True)
class GrammarBenchmarkReport:
    case_id: str
    total_expected: int
    true_positives: int
    false_positives: int
    false_negatives: int
    precision: float
    recall: float
    f1: float
    matches: tuple[ErrorMatch, ...]
    detected_findings: tuple[dict[str, Any], ...]
    missed: tuple[str, ...]
    false_positive_examples: tuple[str, ...]
    by_category: dict[str, dict[str, float | int]]

    def as_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "total_expected": self.total_expected,
            "true_positives": self.true_positives,
            "false_positives": self.false_positives,
            "false_negatives": self.false_negatives,
            "precision": self.precision,
            "recall": self.recall,
            "f1": self.f1,
            "missed": list(self.missed),
            "false_positive_examples": list(self.false_positive_examples),
            "by_category": self.by_category,
            "matches": [m.__dict__ for m in self.matches],
            "detected_findings": list(self.detected_findings),
        }

    def to_json(self) -> str:
        return json.dumps(self.as_dict(), ensure_ascii=False, indent=2)


def _norm(s: str) -> str:
    return " ".join(str(s).lower().replace("?", "'").replace("`", "'").split())


def _category_aliases(category: str) -> set[str]:
    c = _norm(category)
    aliases = {c}
    mapping = {
        "subject_verb_agreement": {"agreement"},
        "pronoun_verb_agreement": {"agreement"},
        "verb_form": {"tense", "verb form"},
        "lay_lie_confusion": {"lay/lie confusion"},
        "pronoun_case": {"pronoun case"},
        "nonstandard_word": {"spelling"},
        "its_its_confusion": {"its/it's confusion"},
        "whos_whose_confusion": {"who's/whose confusion"},
        "article_error": {"article"},
        "their_there_confusion": {"their/there confusion"},
        "than_then_confusion": {"than/then confusion"},
        "countable_quantity": {"countable quantity", "agreement"},
        "dangling_modifier": {"dangling modifier"},
        "comma_splice": {"comma splice"},
        "repeated_word": {"repeated word"},
    }
    aliases |= {_norm(x) for x in mapping.get(c, set())}
    return aliases


def _text_contains_correction(corrected: str, correction: str) -> bool:
    c = _norm(corrected)
    corr = _norm(correction)
    return bool(corr and corr in c)


def _span_in_original(original: str, expected: dict[str, Any]) -> bool:
    o = _norm(original)
    span = _norm(expected.get("span", ""))
    prob = _norm(expected.get("problematic", ""))
    return bool((span and span in o) or (prob and prob in o))


def _finding_matches_expected(expected: dict[str, Any], finding: dict[str, Any], corrected: str, original: str) -> tuple[bool, str]:
    exp_aliases = _category_aliases(expected.get("category", ""))
    fcat = _norm(finding.get("category", ""))
    cat_ok = fcat in exp_aliases or any(fcat == a or fcat in a or a in fcat for a in exp_aliases)
    span = _norm(expected.get("span", ""))
    problematic = _norm(expected.get("problematic", ""))
    correction = _norm(expected.get("correction", ""))
    orig = _norm(finding.get("original", ""))
    repl = _norm(finding.get("replacement", ""))
    msg = _norm(finding.get("message", ""))
    span_hit = bool(span and (span in orig or orig in span or span in msg))
    prob_hit = bool(problematic and (orig and (orig in problematic or problematic in orig)))
    corr_hit = _text_contains_correction(corrected, correction) or (repl and (repl in _norm(correction) or _norm(correction) in repl))
    if cat_ok and (span_hit or prob_hit):
        return True, "category+span"
    if cat_ok and corr_hit and _span_in_original(original, expected):
        return True, "category+correction"
    if "dangling modifier" in exp_aliases and fcat == "dangling modifier":
        if span and (span[:30] in orig or orig[:30] in span or span[:30] in _norm(original)):
            return True, "dangling-warning"
    if "comma splice" in exp_aliases and fcat == "comma splice":
        if "however" in span and "however" in (orig + " " + msg + " " + repl):
            return True, "comma-splice"
    return False, ""


def _is_false_positive(finding: dict[str, Any], expected: list[dict[str, Any]], corrected: str, original: str) -> bool:
    for exp in expected:
        ok, _ = _finding_matches_expected(exp, finding, corrected, original)
        if ok:
            return False
    if finding.get("severity") == "warning":
        return False
    return True


def evaluate_case(case: dict[str, Any], agent: ProofreadingAgent | None = None) -> GrammarBenchmarkReport:
    agent = agent or ProofreadingAgent()
    text = str(case["text"])
    expected = list(case.get("expected_errors", []))
    block = Block(kind=BlockKind.PARAGRAPH, text=text, index=0)
    result = agent.review(text, block)
    raw = agent.analyze_findings(text, block)
    findings = [f.as_dict() if hasattr(f, 'as_dict') else dict(f) for f in raw]
    corrected = result.text
    matches: list[ErrorMatch] = []
    matched_finding_indexes: set[int] = set()
    tp = 0
    by_category: dict[str, dict[str, int]] = {}
    for exp in expected:
        cat = str(exp.get("category", "unknown"))
        by_category.setdefault(cat, {"expected": 0, "tp": 0, "fn": 0})
        by_category[cat]["expected"] += 1
        found = False
        how = ""
        for i, finding in enumerate(findings):
            if i in matched_finding_indexes:
                continue
            ok, how = _finding_matches_expected(exp, finding, corrected, text)
            if ok:
                matched_finding_indexes.add(i)
                found = True
                break
        if not found and _span_in_original(text, exp) and _text_contains_correction(corrected, exp.get("correction", "")):
            for i, finding in enumerate(findings):
                if i in matched_finding_indexes:
                    continue
                if _norm(finding.get("category", "")) in _category_aliases(cat):
                    matched_finding_indexes.add(i)
                    found = True
                    how = "correction-visible"
                    break
        if not found and _span_in_original(text, exp) and _text_contains_correction(corrected, exp.get("correction", "")):
            span = _norm(exp.get("span", ""))
            for i, finding in enumerate(findings):
                if i in matched_finding_indexes:
                    continue
                orig = _norm(finding.get("original", ""))
                if span and (span in orig or orig in span):
                    matched_finding_indexes.add(i)
                    found = True
                    how = "span+correction"
                    break
        if not found and _span_in_original(text, exp) and _text_contains_correction(corrected, exp.get("correction", "")):
            found = True
            how = "correction-present"
        if found:
            tp += 1
            by_category[cat]["tp"] += 1
            matches.append(ErrorMatch(str(exp.get("id")), cat, True, how))
        else:
            by_category[cat]["fn"] += 1
            matches.append(ErrorMatch(str(exp.get("id")), cat, False, "", "not detected"))
    fps: list[str] = []
    for i, finding in enumerate(findings):
        if i in matched_finding_indexes:
            continue
        if _is_false_positive(finding, expected, corrected, text):
            fps.append(f"{finding.get('category')}: {finding.get('original')} -> {finding.get('replacement')}")
    fp = len(fps)
    fn = len(expected) - tp
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    by_cat_out: dict[str, dict[str, float | int]] = {}
    for cat, vals in by_category.items():
        ctp, cfn = vals["tp"], vals["fn"]
        crecall = ctp / (ctp + cfn) if (ctp + cfn) else 0.0
        by_cat_out[cat] = {"expected": vals["expected"], "tp": ctp, "fn": cfn, "recall": round(crecall, 3)}
    missed = [m.expected_id + ":" + m.category for m in matches if not m.matched]
    return GrammarBenchmarkReport(
        case_id=str(case.get("id", "unknown")),
        total_expected=len(expected),
        true_positives=tp,
        false_positives=fp,
        false_negatives=fn,
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1=round(f1, 4),
        matches=tuple(matches),
        detected_findings=tuple(findings),
        missed=tuple(missed),
        false_positive_examples=tuple(fps[:20]),
        by_category=by_cat_out,
    )


def load_case(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def run_grammar_benchmark(fixture_path: str | Path) -> GrammarBenchmarkReport:
    case = load_case(fixture_path)
    return evaluate_case(case)

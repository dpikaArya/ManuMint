"""Deterministic, local proofreading agent.

High-precision rules only: the agent fixes clear spelling, punctuation,
article, and agreement errors and leaves correct sentences untouched. It never
edits tables or reference lists, and it refuses suggestions that alter numbers.
"""

from __future__ import annotations

import re

from manumint.agents.base import BaseTextAgent, ReviewResult, match_case
from manumint.core.models import Block, BlockKind, SuggestionKind

_MISSPELLINGS = {
    "accomodate": "accommodate",
    "accomodated": "accommodated",
    "adress": "address",
    "adresses": "addresses",
    "alot": "a lot",
    "ammount": "amount",
    "analize": "analyze",
    "analized": "analyzed",
    "apear": "appear",
    "apparant": "apparent",
    "aswell": "as well",
    "basicly": "basically",
    "begining": "beginning",
    "calender": "calendar",
    "catagory": "category",
    "comittee": "committee",
    "comparision": "comparison",
    "concensus": "consensus",
    "concious": "conscious",
    "correspondance": "correspondence",
    "could of": "could have",
    "critera": "criteria",
    "decison": "decision",
    "definately": "definitely",
    "descision": "decision",
    "diffrence": "difference",
    "dissapear": "disappear",
    "enviroment": "environment",
    "everytime": "every time",
    "existance": "existence",
    "experiemnt": "experiment",
    "experiemnts": "experiments",
    "familar": "familiar",
    "finaly": "finally",
    "freind": "friend",
    "goverment": "government",
    "happend": "happened",
    "hieght": "height",
    "immediatly": "immediately",
    "incase": "in case",
    "independant": "independent",
    "infact": "in fact",
    "irregardless": "regardless",
    "knowlege": "knowledge",
    "maintainance": "maintenance",
    "millenium": "millennium",
    "neccessary": "necessary",
    "necesary": "necessary",
    "noticable": "noticeable",
    "occassion": "occasion",
    "occured": "occurred",
    "occurence": "occurrence",
    "occuring": "occurring",
    "perharps": "perhaps",
    "persistant": "persistent",
    "posession": "possession",
    "prefered": "preferred",
    "priviledge": "privilege",
    "publically": "publicly",
    "recieve": "receive",
    "recieved": "received",
    "recomend": "recommend",
    "refered": "referred",
    "reguardless": "regardless",
    "relevent": "relevant",
    "reasearch": "research",
    "resistence": "resistance",
    "seperate": "separate",
    "seperated": "separated",
    "significiant": "significant",
    "similer": "similar",
    "succesful": "successful",
    "sucess": "success",
    "sucessful": "successful",
    "sucessfully": "successfully",
    "supercede": "supersede",
    "treshold": "threshold",
    "truely": "truly",
    "untill": "until",
    "wierd": "weird",
    "wich": "which",
    "withold": "withhold",
    "would of": "would have",
    "should of": "should have",
    "thier": "their",
    "teh": "the",
}

_MISSPELLING_RE = re.compile(
    r"\b("
    + "|".join(sorted((re.escape(word) for word in _MISSPELLINGS), key=len, reverse=True))
    + r")\b",
    re.IGNORECASE,
)

_DOUBLE_WORD_RE = re.compile(r"\b([A-Za-z]{2,})\s+\1\b", re.IGNORECASE)
_DOUBLE_WORD_EXCEPTIONS = {"had", "that"}

_GRAMMAR_PHRASES: tuple[tuple[re.Pattern[str], str, str], ...] = (
    (re.compile(r"\bdepend of\b", re.IGNORECASE), "depend on", "Preposition"),
    (re.compile(r"\bdepends of\b", re.IGNORECASE), "depends on", "Preposition"),
    (re.compile(r"\bdepended of\b", re.IGNORECASE), "depended on", "Preposition"),
    (re.compile(r"\bdepending of\b", re.IGNORECASE), "depending on", "Preposition"),
    (re.compile(r"\bin the basis of\b", re.IGNORECASE), "on the basis of", "Preposition"),
    (re.compile(r"\bbased off\b", re.IGNORECASE), "based on", "Preposition"),
    (re.compile(r"\bresponsible of\b", re.IGNORECASE), "responsible for", "Preposition"),
    (re.compile(r"\bassociated to\b", re.IGNORECASE), "associated with", "Preposition"),
    (re.compile(r"\bin contrast of\b", re.IGNORECASE), "in contrast to", "Preposition"),
    (re.compile(r"\bdespite of\b", re.IGNORECASE), "despite", "Preposition"),
    (re.compile(r"\bhave showed\b", re.IGNORECASE), "have shown", "Tense"),
    (re.compile(r"\bhas showed\b", re.IGNORECASE), "has shown", "Tense"),
    (re.compile(r"\bhad showed\b", re.IGNORECASE), "had shown", "Tense"),
    (re.compile(r"\bwas showed\b", re.IGNORECASE), "was shown", "Tense"),
    (re.compile(r"\bwere showed\b", re.IGNORECASE), "were shown", "Tense"),
    (re.compile(r"\bhave be\b", re.IGNORECASE), "have been", "Tense"),
    (re.compile(r"\bhas be\b", re.IGNORECASE), "has been", "Tense"),
    (re.compile(r"\bhad be\b", re.IGNORECASE), "had been", "Tense"),
    (re.compile(r"\bdid not showed\b", re.IGNORECASE), "did not show", "Tense"),
    (re.compile(r"\bdoes not showed\b", re.IGNORECASE), "does not show", "Tense"),
    (re.compile(r"\bdo not showed\b", re.IGNORECASE), "do not show", "Tense"),
)

_ARTICLE_RE = re.compile(r"\b([Aa]n?)\s+([a-z][a-z'-]*)")
_YOU_SOUND_WORDS = {
    "euro",
    "european",
    "one",
    "once",
    "ubiquitous",
    "ufo",
    "unified",
    "uniform",
    "uniformly",
    "union",
    "unions",
    "unique",
    "unit",
    "units",
    "universal",
    "universally",
    "universities",
    "university",
    "uranium",
    "urine",
    "useful",
    "usefully",
    "user",
    "users",
    "usual",
    "usually",
    "uterus",
    "utilities",
    "utility",
}
_SILENT_H_WORDS = ("heir", "honest", "honor", "honour", "hour")

_PLURAL_AGREEMENT_RE = re.compile(
    r"\b(the|these|those|many|several|all|our)\s+"
    r"(results|findings|studies|experiments|samples|values|measurements|analyses|observations)\s+"
    r"(shows|indicates|suggests|demonstrates|confirms|reveals)\b",
    re.IGNORECASE,
)

_SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([,.;:!?])")
_SPACE_AFTER_PUNCT_RE = re.compile(r"([,;:])(?=[A-Za-z])")

_ALLOWED_LOWERCASE_STARTS = (
    "e.g.",
    "i.e.",
    "cf.",
    "vs.",
    "in vitro",
    "in vivo",
    "ex vivo",
    "mrna",
    "trna",
    "rrna",
    "edna",
    "ipsc",
    "ph",
    "p-value",
    "p-values",
    "kpa",
    "mpa",
)


def _fix_misspellings(text: str) -> tuple[str, list[str]]:
    reasons: list[str] = []

    def replace(match: re.Match[str]) -> str:
        word = match.group(0)
        replacement = match_case(word, _MISSPELLINGS[word.lower()])
        reasons.append(f"Spelling: '{word}' -> '{replacement}'")
        return replacement

    return _MISSPELLING_RE.sub(replace, text), reasons


def _fix_grammar_phrases(text: str) -> tuple[str, list[str]]:
    reasons: list[str] = []

    for pattern, replacement, label in _GRAMMAR_PHRASES:

        def replace(
            match: re.Match[str],
            replacement: str = replacement,
            label: str = label,
        ) -> str:
            original = match.group(0)
            updated = match_case(original, replacement)
            reasons.append(f"{label}: '{original}' -> '{updated}'")
            return updated

        text = pattern.sub(replace, text)

    return text, reasons


def _fix_double_words(text: str) -> tuple[str, list[str]]:
    reasons: list[str] = []

    def replace(match: re.Match[str]) -> str:
        word = match.group(1)
        if word.lower() in _DOUBLE_WORD_EXCEPTIONS:
            return match.group(0)
        reasons.append(f"Repeated word: removed duplicate '{word}'")
        return word

    return _DOUBLE_WORD_RE.sub(replace, text), reasons


def _needs_an(word: str) -> bool:
    lower = word.lower()
    if lower.startswith(_SILENT_H_WORDS):
        return True
    if lower in _YOU_SOUND_WORDS:
        return False
    return lower[:1] in "aeiou"


def _fix_articles(text: str) -> tuple[str, list[str]]:
    reasons: list[str] = []

    def replace(match: re.Match[str]) -> str:
        article, word = match.group(1), match.group(2)
        wants_an = _needs_an(word)
        is_an = article.lower() == "an"
        if wants_an == is_an:
            return match.group(0)
        replacement = match_case(article, "an" if wants_an else "a")
        reasons.append(f"Article: '{article} {word}' -> '{replacement} {word}'")
        return f"{replacement} {word}"

    return _ARTICLE_RE.sub(replace, text), reasons


def _fix_plural_agreement(text: str) -> tuple[str, list[str]]:
    reasons: list[str] = []

    def replace(match: re.Match[str]) -> str:
        determiner, subject, verb = match.group(1), match.group(2), match.group(3)
        corrected = match_case(verb, verb[:-1])
        reasons.append(f"Agreement: '{subject} {verb}' -> '{subject} {corrected}'")
        return f"{determiner} {subject} {corrected}"

    return _PLURAL_AGREEMENT_RE.sub(replace, text), reasons


def _fix_punctuation_spacing(text: str) -> tuple[str, list[str]]:
    reasons: list[str] = []
    updated = _SPACE_BEFORE_PUNCT_RE.sub(r"\1", text)
    if updated != text:
        reasons.append("Punctuation: removed space before punctuation")

    before = updated
    updated = _SPACE_AFTER_PUNCT_RE.sub(r"\1 ", updated)
    if updated != before:
        reasons.append("Punctuation: added space after punctuation")

    return updated, reasons


def _capitalize_start(text: str, block: Block) -> tuple[str, list[str]]:
    if block.kind is not BlockKind.PARAGRAPH or not text:
        return text, []
    stripped = text.lstrip()
    if not stripped or not stripped[0].islower():
        return text, []
    first_token = stripped.split(maxsplit=1)[0].lower()
    if first_token.startswith(_ALLOWED_LOWERCASE_STARTS):
        return text, []
    if re.match(r"^[a-z]{1,3}\d", first_token):
        return text, []
    leading = text[: len(text) - len(stripped)]
    updated = leading + stripped[0].upper() + stripped[1:]
    return updated, ["Capitalization: capitalized the first letter of the paragraph"]


class ProofreadingAgent(BaseTextAgent):
    """Spelling, punctuation, article, agreement, and capitalization fixes."""

    name = "proofreading"
    block_kinds = frozenset({BlockKind.PARAGRAPH, BlockKind.CAPTION})

    def review(self, text: str, block: Block) -> ReviewResult:
        reasons: list[str] = []

        updated, found = _fix_misspellings(text)
        text = updated
        reasons.extend(found)

        updated, found = _fix_grammar_phrases(text)
        text = updated
        reasons.extend(found)

        updated, found = _fix_double_words(text)
        text = updated
        reasons.extend(found)

        updated, found = _fix_articles(text)
        text = updated
        reasons.extend(found)

        updated, found = _fix_plural_agreement(text)
        text = updated
        reasons.extend(found)

        updated, found = _fix_punctuation_spacing(text)
        text = updated
        reasons.extend(found)

        updated, found = _capitalize_start(text, block)
        text = updated
        reasons.extend(found)

        return ReviewResult(
            text=text,
            reasons=tuple(dict.fromkeys(reasons)),
            kind=SuggestionKind.GRAMMAR,
        )

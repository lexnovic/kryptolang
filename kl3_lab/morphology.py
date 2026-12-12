"""English spelling hypotheses. No test corpus or external lexicon is used."""

from functools import lru_cache
import re
from typing import NamedTuple

from .language import Verb, verbs


class Analysis(NamedTuple):
    lemma: str
    role: str


@lru_cache(maxsize=1)
def _lexicon():
    bases = {v.base: v for v in verbs()}
    forms = {word: Analysis(v.base, role) for v in verbs() for role, word in v.forms()}
    return bases, forms


def _check_word(word):
    if not isinstance(word, str) or not re.fullmatch("[a-z]+", word):
        raise ValueError("Expected one lowercase English word (a-z).")


def _extension(base):
    """Consonant before -ed or -ing. Stress is only approximated here."""
    if re.search(r"[aeiou]c$", base):
        return "k"
    if re.fullmatch(r"[^aeiou]*[aeiou][^aeiouwxyc]", base.replace("qu", "q")):
        return base[-1]
    if base.endswith(("fer", "mit", "cur", "pel", "gret", "trol")):
        return base[-1]
    return ""


def paradigm(lemma: str) -> Verb:
    """Generate forms from an explicit lemma, using the original 100 entries first."""
    _check_word(lemma)
    bases, _ = _lexicon()
    if lemma in bases:
        return bases[lemma]

    stem = lemma + _extension(lemma)
    if re.search(r"[^aeiou]y$", lemma):
        past = lemma[:-1] + "ied"
        third = lemma[:-1] + "ies"
    else:
        past = lemma + "d" if lemma.endswith("e") else stem + "ed"
        needs_es = re.search(r"(?:[sxz]|[cs]h|[^aeiou]o)$", lemma)
        third = (stem if lemma.endswith("z") else lemma) + ("es" if needs_es else "s")

    if lemma.endswith("ie"):
        stem = lemma[:-2] + "y"
    elif len(lemma) > 1 and lemma.endswith("e") and not lemma.endswith(("ee", "ye", "oe")):
        stem = lemma[:-1]
    return Verb(lemma, past, stem + "ing", third, "predicted")


def _hypotheses(word):
    """Prefer spelling changes over literal stripping, then try restoring final e."""
    if word.endswith("s"):
        if word.endswith("ies"):
            yield Analysis(word[:-3] + "y", "third")
        if word.endswith("zzes"):
            yield Analysis(word[:-3], "third")
        if word.endswith("es"):
            yield Analysis(word[:-2], "third")
        yield Analysis(word[:-1], "third")
    for suffix, role in (("ed", "past"), ("ing", "ing")):
        if not word.endswith(suffix):
            continue
        stem = word[:-len(suffix)]
        if role == "past" and stem.endswith("i"):
            yield Analysis(stem[:-1] + "y", role)
        if role == "ing" and len(stem) == 2 and stem.endswith("y"):
            yield Analysis(stem[:-1] + "ie", role)
        if len(stem) >= 3 and stem[-1] == stem[-2] and stem[-1] not in "fls":
            yield Analysis(stem[:-1], role)
        if stem.endswith("ick") and len(stem) > 4:
            yield Analysis(stem[:-1], role)
        if stem.endswith(("v", "iz", "bl", "at", "duc", "nc", "rg", "dg")):
            yield Analysis(stem + "e", role)
        yield Analysis(stem, role)
        yield Analysis(stem + "e", role)


def analyse(word: str) -> Analysis:
    """Guess a lemma and role from one spelling. Always regenerate the exact input."""
    _check_word(word)
    _, forms = _lexicon()
    if word in forms:
        return forms[word]
    for guess in _hypotheses(word):
        if len(guess.lemma) >= 2 and getattr(paradigm(guess.lemma), guess.role) == word:
            return guess
    return Analysis(word, "base")

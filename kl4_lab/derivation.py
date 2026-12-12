"""English word families for KL4. An analysis is a reversible spelling guess."""

import re


# The indices are part of the KL4 format.
KINDS = (
    "base", "agent", "agents", "ing", "ful", "less", "ness", "ly", "able",
    "plural", "past", "third", "participle",
)

# An isolated function word gives little evidence for stripping a suffix.
_FUNCTIONS = frozenset("""
    a an the this that these those each either neither other others another
    i me my mine you your yours he him his she her hers it its we us our ours
    they them their theirs who whom whose what which where when why how
    am is are was were as and or but if unless than then thus so yes no
    after before over under across towards until since only always ever never
    here there already very just also less more rather instead together sometimes
""".split())

# Common unanalyzable endings. In particular, "mother" is not "moth + er".
_OPAQUE = frozenset("""
    father mother brother sister daughter water river paper number order summer
    winter silver dinner better news series species
""".split())

_PLURALS = {
    "child": "children", "man": "men", "woman": "women", "person": "people",
    "tooth": "teeth", "foot": "feet", "mouse": "mice", "goose": "geese",
}


def _check(word):
    if not isinstance(word, str) or not re.fullmatch("[a-z]+", word):
        raise ValueError("Expected one lowercase ASCII word (a-z).")


def derive(lemma: str, kind: str) -> str:
    """Apply one spelling rule. The caller chooses the intended reading."""
    _check(lemma)
    if kind not in KINDS:
        raise ValueError("Unknown KL4 word kind.")
    if kind == "base":
        return lemma
    if kind in ("past", "third", "participle", "ing"):
        from .english import surface

        return surface(lemma, kind)

    stem = lemma[:-1] + "i" if re.search("[^aeiou]y$", lemma) else lemma
    if kind == "plural":
        if lemma in _PLURALS:
            return _PLURALS[lemma]
        if stem != lemma:
            return stem + "es"
        if re.fullmatch(r"[^aeiou]*[aeiou]z", lemma.replace("qu", "q")):
            return lemma + "zes"
        return lemma + ("es" if re.search(r"(?:[sxz]|[cs]h|[^aeiou]o)$", lemma) else "s")
    if kind == "ly":
        if lemma.endswith("ic") and lemma != "public":
            return lemma + "ally"
        if re.search("[^aeiou]le$", lemma):
            return lemma[:-1] + "y"
        if lemma.endswith("ll"):
            return lemma + "y"
        if lemma in ("true", "due"):
            return lemma[:-1] + "ly"
    if kind in ("ness", "less", "ful", "ly"):
        return stem + kind

    # The -ing stem already handles consonant doubling (run), -ck (panic)
    # and silent e. Retain the e in e.g. changeable and noticeable.
    if kind == "able" and lemma.endswith(("ce", "ge", "ee", "ie", "oe", "ye")):
        return lemma + "able"
    if kind in ("agent", "agents") and lemma.endswith("e"):
        return lemma + ("r" if kind == "agent" else "rs")
    if stem == lemma or lemma == "fly":
        stem = derive(lemma, "ing")[:-3]
    return stem + {"agent": "er", "agents": "ers", "able": "able"}[kind]


def _stems(stem, kind):
    """Try productive spelling changes before a literal suffix split."""
    if stem.endswith("i"):
        yield stem[:-1] + "y"
    if kind == "ly":
        if stem.endswith("ical"):
            yield stem[:-2]
        if stem in ("ful", "dul"):
            yield stem + "l"
        if stem in ("tru", "du"):
            yield stem + "e"
        if stem.endswith(("ab", "ib", "mp", "mb", "gent")):
            yield stem + "le"
        yield stem
    elif kind == "plural":
        if stem.endswith("ie"):
            yield stem[:-2] + "y"
        if stem.endswith("zze"):
            yield stem[:-2]
        if stem.endswith("e"):
            yield stem[:-1]
        yield stem
    elif kind in ("agent", "agents", "able"):
        if len(stem) >= 3 and stem[-1] == stem[-2] and stem[-1] not in "fls":
            yield stem[:-1]
        if stem.endswith("ick") and len(stem) > 4:
            yield stem[:-1]
        if stem.endswith(("v", "iz", "at", "duc", "nc", "rg", "dg", "bl", "tl")):
            yield stem + "e"
        yield stem
        yield stem + "e"
    else:
        yield stem


def analyse_word(word: str) -> tuple[str, str]:
    """Prefer a known verb, then productive derivatives and ordinary plurals.

    Spelling alone cannot distinguish e.g. noun plurals from third persons.
    For a supplied analysis use derive() directly.
    """
    _check(word)
    if word in _FUNCTIONS or word in _OPAQUE:
        return word, "base"

    from .english import known_forms
    from kl3_lab.morphology import analyse

    known = known_forms()
    for kind in ("base", "past", "participle", "ing", "third"):
        lemma = known.get((word, kind))
        if lemma and derive(lemma, kind) == word:
            return lemma, kind

    for lemma, form in _PLURALS.items():
        if word == form and derive(lemma, "plural") == word:
            return lemma, "plural"

    if word.endswith(("ing", "ed")):
        lemma, kind = analyse(word)
        if (kind in ("ing", "past") and len(lemma) >= 3 and re.search("[aeiouy]", lemma)
                and derive(lemma, kind) == word):
            return lemma, kind

    for suffix, kind in (
        ("ness", "ness"), ("less", "less"), ("ful", "ful"), ("able", "able"),
        ("ly", "ly"), ("ers", "agents"), ("er", "agent"), ("s", "plural"),
    ):
        if not word.endswith(suffix):
            continue
        if kind == "agents" and word[:-1] in _OPAQUE:
            continue
        first = None
        for lemma in _stems(word[:-len(suffix)], kind):
            if len(lemma) < 2 or not re.search("[aeiouy]", lemma):
                continue
            if derive(lemma, kind) != word:
                continue
            if (lemma, "base") in known:
                return lemma, kind
            if len(lemma) >= 3 and lemma not in _FUNCTIONS and first is None:
                first = lemma
        if first:
            return first, kind
    return word, "base"

"""Reversible English verb analysis for a small subset of single clauses."""

from dataclasses import dataclass
from functools import lru_cache
import re

from kl3_lab import analyse, paradigm, verbs


@dataclass(frozen=True)
class Clause:
    roles: tuple[str, ...]
    lemma: str
    form: str
    tense: str
    number: str
    question: bool


_FORMS = ("base", "past", "third", "ing", "participle")
_PAST = {
    "be": "was", "become": "became", "blow": "blew", "ring": "rang", "rise": "rose",
    "sell": "sold", "spend": "spent", "lend": "lent", "win": "won",
    "read": "read", "cut": "cut", "put": "put", "let": "let",
    "set": "set", "hit": "hit", "hurt": "hurt", "shut": "shut",
}
_PARTICIPLE = {
    "be": "been", "become": "become", "begin": "begun", "blow": "blown", "break": "broken",
    "choose": "chosen", "come": "come", "do": "done", "draw": "drawn",
    "drink": "drunk", "drive": "driven", "eat": "eaten", "fall": "fallen",
    "fly": "flown", "forget": "forgotten", "get": "gotten", "give": "given",
    "go": "gone", "grow": "grown", "hide": "hidden", "know": "known",
    "ride": "ridden", "ring": "rung", "rise": "risen", "run": "run",
    "saw": "sawn", "see": "seen", "sing": "sung", "speak": "spoken",
    "swim": "swum", "take": "taken", "wear": "worn", "write": "written",
}


def surface(lemma: str, form: str) -> str:
    """Regenerate the lowercase lexical word without consulting its context."""
    verb = paradigm(lemma)
    if form == "participle":
        return _PARTICIPLE.get(lemma, _PAST.get(lemma, verb.past))
    if form == "past":
        return _PAST.get(lemma, verb.past)
    if form == "third" and lemma == "be":
        return "is"
    if form in ("base", "third", "ing"):
        return getattr(verb, form)
    raise ValueError("Unknown English verb form.")


@lru_cache(maxsize=1)
def known_forms() -> dict[tuple[str, str], str]:
    """Index by (spelling, form), so saw and read can have multiple analyses."""
    bases = [v.base for v in verbs()] + list(_PAST) + list(_PARTICIPLE)
    bases += "chase flarn like need want use visit wait turn bark rust greet".split()
    return {(surface(base, form), form): base for base in dict.fromkeys(bases) for form in _FORMS}


_WH = set("what when where why how which who whom whose".split())
_PRONOUNS = set("i you he she it we they someone everyone nobody everybody".split())
_DET = set("the a an my your his her its our their this that those these some each both no all".split())
_ADJECTIVES = set("big little small tall young old new red blue green brown black white happy tired".split())
_PLURAL = set("we they people children men women mice teeth feet".split())
_CARDINALS = set("""one two three four five six seven eight nine ten eleven twelve thirteen fourteen
                    fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty
                    seventy eighty ninety hundred thousand""".split())
_PARTITIVES = _CARDINALS | {"both", "all", "each", "either", "neither", "some"}
_TIMES = set("""night morning afternoon evening day week month year summer winter spring autumn
                monday tuesday wednesday thursday friday saturday sunday""".split())
_NEGATION = {"not", "never"}
_ADVERBS = set("always often sometimes usually also still just already really yet slowly quickly".split())
_BE = {"am", "is", "are", "was", "were"}
_HAVE = {"have", "has", "had"}
_MODAL = {"will", "shall", "can"}
_AUX = _BE | _HAVE | _MODAL | {"do", "does", "did"}
_NEGATIVE = {v + "n't": v for v in _AUX - {"am", "will", "shall", "can"}}
_NEGATIVE.update({"won't": "will", "can't": "can", "cannot": "can"})
_BOUND = {"m": "am", "re": "are", "ve": "have", "ll": "will", "s": "is/has", "d": "had"}
_FUNCTION = set("of on at for to with in under from by and or but if because while".split())
_NONVERBS = _FUNCTION | _WH | _PRONOUNS | _DET | _NEGATION | _ADVERBS | {"me", "him", "us", "them"}


def _aux(word):
    return word if word in _AUX else _NEGATIVE.get(word)


def _subject(words, start):
    """Return end, number, and any auxiliary fused into the subject token."""
    if start >= len(words):
        return None
    head, _, suffix = words[start].partition("'")
    if head in _PRONOUNS or (start == 0 and head in {"who", "what"}):
        if suffix and suffix not in _BOUND:
            return None
        return start + 1, "pl" if head in _PLURAL else "sg", _BOUND.get(suffix)
    if head in {"this", "that", "these", "those"} and start + 1 < len(words) and _aux(words[start + 1]):
        return start + 1, "pl" if head in {"these", "those"} else "sg", None
    if words[start:start + 2] == ["no", "one"]:
        return start + 2, "sg", None
    i, number = start, None
    if head in _PARTITIVES and start + 2 < len(words) and words[start + 1] == "of":
        # "Each of the boys" takes singular agreement despite the plural noun.
        number = "sg" if head in {"one", "each", "either", "neither"} else "pl"
        i += 2
        if words[i] in {"us", "you", "them"}:
            return i + 1, number, None
    if words[i] in _DET:
        i += 1
    if i < len(words) and words[i] in _CARDINALS:
        number = number or ("sg" if words[i] == "one" else "pl")
        i += 1
    while i < len(words) and words[i] in _ADJECTIVES:
        i += 1
    if i >= len(words) or words[i] in _NONVERBS or _aux(words[i]) or "'" in words[i]:
        return None
    head = words[i]
    plural = head in _PLURAL or (head.endswith("s") and not head.endswith(("ss", "us", "is")))
    return i + 1, number or ("pl" if plural else "sg"), None


def _match(word, forms, *, allow_base=False):
    """Prefer a known paradigm before trying KL3's productive spelling rules."""
    if word in _NONVERBS or word in _ADJECTIVES or "'" in word:
        return None
    index = known_forms()
    for form in forms:
        if (word, form) in index:
            return index[word, form], form
    if any((word, other) in index for other in _FORMS) or _aux(word):
        return None
    lemma, form = analyse(word)
    if form == "past" and "participle" in forms:
        form = "participle"
    if form in forms and (form != "base" or allow_base):
        return lemma, form
    return None


def _skip(words, i):
    while i < len(words) and words[i] in _NEGATION | _ADVERBS:
        i += 1
    return i


def _after_aux(aux):
    if aux in _HAVE:
        return ("participle",)
    if aux in _BE or aux == "be":
        return ("ing", "participle")
    return ("base",)


def _wh_subject(words):
    """The question word itself can be S when no separate subject intervenes."""
    if words[0] not in {"who", "what"} or len(words) < 2:
        return False
    aux = _aux(words[1])
    if not aux:
        return not (words[0] == "what" and len(words) > 2 and _aux(words[2]))
    i = _skip(words, 2)
    if i == len(words):
        return False
    return _match(words[i], _after_aux(aux)) is not None


def _predicate(words, roles, i, auxiliary, third):
    """Find the lexical word after a subject and optional inverted auxiliary."""
    inverted = auxiliary and "A" in roles
    i = _skip(words, i)
    if not auxiliary and i < len(words) and _aux(words[i]):
        auxiliary = _aux(words[i])
        roles[i] = "A"
        i = _skip(words, i + 1)
    if i == len(words):
        return None

    if not auxiliary:
        # A third-person singular subject rules out present "read".
        present = "third" if third else "base"
        past = words[i] == "saw" or "yesterday" in words or "ago" in words or any(
            w == "last" and unit in _TIMES for w, unit in zip(words, words[1:]))
        # A non-third-person subject plus a complement also gives a slot for
        # novel bare verbs. Without that context require a known base.
        match = _match(words[i], ("past", present) if past else (present, "past"),
                       allow_base=not third and i + 1 < len(words))
        if match:
            return i, match, "past" if match[1] == "past" else "present"
        return None

    if auxiliary == "is/has":
        auxiliary = "is" if words[i].endswith("ing") else "has"
    tense = "past" if auxiliary in {"was", "were", "had", "did"} else "present"
    if auxiliary in {"will", "shall"}:
        tense = "future"
    # A modal can precede a perfect or progressive, as in "will have been reading".
    if auxiliary in _MODAL and words[i] in {"have", "be"}:
        j = _skip(words, i + 1)
        if j < len(words) and _match(words[j], _after_aux(words[i])):
            auxiliary = words[i]
            roles[i] = "A"
            i = j
    if auxiliary in _HAVE and words[i] == "been":
        j = _skip(words, i + 1)
        if j < len(words) and _match(words[j], ("ing", "participle")):
            roles[i] = "A"
            auxiliary = "be"
            i = j
    forms = _after_aux(auxiliary)
    match = _match(words[i], forms, allow_base=inverted or auxiliary in _MODAL or "N" in roles
                   or any(w in _NEGATIVE for w in words))
    if match:
        return i, match, tense
    if any((words[i], f) in known_forms() for f in ("past", "third", "ing", "participle")):
        return None
    # Finite have/do and is/was can themselves head the predicate.
    if roles.count("A") == 1 and auxiliary in _HAVE | {"do", "does", "did", "is", "was"}:
        pos = roles.index("A")
        if words[pos] == auxiliary:
            match = _match(auxiliary, ("base", "past", "third"))
            if match:
                return pos, match, tense
    return None


def parse_clause(words: list[str], question: bool = False) -> Clause | None:
    """Parse one clause, keeping a single role for each original token.

    Subject contractions such as "she's" stay in S. Explicit or negated
    auxiliaries get A. A subject "who" gets S, an object "who" gets W.
    Ambiguous "you" defaults to singular.
    """
    if not words or any(not isinstance(w, str) or not re.fullmatch("[A-Za-z]+(?:['’][A-Za-z]+)?", w)
                        for w in words):
        return None
    words = [w.lower().replace("’", "'") for w in words]
    roles = ["N" if w in _NEGATION else "O" for w in words]
    i = 0
    if _wh_subject(words):
        question = True
    elif words[0] in _WH:
        roles[0] = "W"
        i = 1
        if words[0] in {"what", "which", "whose"} and len(words) > 2 and _aux(words[2]):
            i = 2  # "Which book did ...": book is a fronted object.
    elif len(words) > 1 and words[0] in {"last", "next", "this", "every"} and words[1] in _TIMES:
        i = 2
    elif words[0] in {"yesterday", "today", "tomorrow"}:
        i = 1
    if i == len(words):
        return None
    front = _aux(words[i])
    if front:
        roles[i] = "A"
        i += 1
        question = True
    elif roles[0] == "W":
        return None
    subject = _subject(words, i)
    if not subject:
        return None
    end, number, bound = subject
    if end < len(words) and words[end] == "and":
        other = _subject(words, end + 1)
        if not other or bound or other[2]:
            return None
        end, number = other[0], "pl"
    if front and bound:
        return None
    roles[i:end] = ["S"] * (end - i)
    third = number == "sg" and words[i].split("'")[0] not in {"i", "you"}
    result = _predicate(words, roles, end, front or bound, third)
    if not result:
        return None
    pos, (lemma, form), tense = result
    if surface(lemma, form) != words[pos]:
        return None
    roles[pos] = "V"
    return Clause(tuple(roles), lemma, form, tense, number, question)

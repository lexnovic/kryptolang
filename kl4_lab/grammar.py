"""Reproducible grammar choices and compact, reversible English clause cues."""

from dataclasses import dataclass
import hmac
from itertools import permutations


MODELS = ("agglutinative", "fusional", "analytic")
TENSES = ("present", "past", "future")
NUMBERS = ("sg", "pl")
FORMS = ("base", "past", "third", "ing", "participle")
ORDERS = tuple("".join(p) for p in permutations("SVO"))
MAX_CLAUSE = 64


def pick(key, field, choices):
    digest = hmac.digest(key, b"kl4/v1/" + field.encode("ascii"), "sha256")
    return choices[int.from_bytes(digest, "big") % len(choices)]


@dataclass(frozen=True)
class Grammar:
    model: str
    order: str
    question_order: str
    dependent_order: str
    wh_first: bool
    auxiliary_first: bool
    negation_first: bool
    number_first: bool
    particles_first: bool
    polarity_agreement: bool

    @classmethod
    def generate(cls, key, model="auto"):
        if model == "auto":
            model = pick(key, "model", MODELS)
        if model not in MODELS:
            raise ValueError("Expected auto, agglutinative, fusional or analytic.")
        order = pick(key, "main", ORDERS)
        alternatives = tuple(x for x in ORDERS if x != order)
        return cls(model, order, pick(key, "question", alternatives),
                   pick(key, "dependent", alternatives),
                   *(pick(key, field, (False, True)) for field in
                     ("wh", "auxiliary", "negative", "number", "particles", "polarity")))

    def permutation(self, roles, question, dependent):
        """Move entire phrases while preserving their internal order."""
        order = self.question_order if question else self.dependent_order if dependent else self.order
        verb = "AV" if self.auxiliary_first else "VA"
        verb = "N" + verb if self.negation_first else verb + "N"
        order = order.replace("V", verb)
        order = "W" + order if self.wh_first else order + "W"
        return sorted(range(len(roles)), key=lambda i: order.index(roles[i]))


def form_order(roles, tense, number):
    """Reserve zero for the predictable English spelling. Keep exceptions exact."""
    default = "base"
    if "A" not in roles:
        if tense == "past":
            default = "past"
        elif tense == "present" and number == "sg":
            default = "third"
    return (default,) + tuple(f for f in FORMS if f != default)


# Small ranks give common sequences a short cue. Long complements often
# contribute only their length. Other sequences use a bijective base-six rank.
_HEADS = ("SV", "SSV", "SAV", "ASV", "SANV", "WASV", "SSSV", "SSAV", "SSANV",
          "SSSSV", "SOV", "SSOV", "OSV", "OSSV")
_ESCAPE = len(_HEADS) * MAX_CLAUSE
_ROLES = "SVOANW"


class Cues:
    """V(CV)* marks the next clause. The vowel 'a' is reserved for literals."""

    def __init__(self, vowels, syllables):
        self.initials = vowels.replace("a", "")
        self.digits = syllables
        self.index = {s: n for n, s in enumerate(syllables)}

    def encode(self, roles, form_index, question, dependent):
        pattern = "".join(roles)
        if (type(form_index) is not int or form_index not in range(len(FORMS))
                or type(question) is not bool or type(dependent) is not bool
                or len(pattern) > MAX_CLAUSE or pattern.count("V") != 1 or "S" not in pattern):
            raise ValueError("Invalid clause structure or form index.")
        head = pattern.rstrip("O")
        if head in _HEADS:
            rank = _HEADS.index(head) + len(_HEADS) * (len(pattern) - len(head))
        else:
            rank = 0
            for role in pattern:
                rank = rank * len(_ROLES) + _ROLES.index(role) + 1
            rank += _ESCAPE
        number = (4 * rank + 2 * dependent + question) * len(FORMS) + form_index
        number, first = divmod(number, len(self.initials))
        parts = [self.initials[first]]
        while number:
            number, n = divmod(number - 1, len(self.digits))
            parts.append(self.digits[n])
        return "".join(parts)

    def decode(self, cue):
        if not cue or len(cue) > 2 * MAX_CLAUSE + 3 or len(cue) % 2 != 1:
            raise ValueError("Invalid clause cue.")
        number = 0
        for i in range(len(cue) - 2, 0, -2):
            part = cue[i:i+2]
            if part not in self.index:
                raise ValueError("Invalid cue syllable.")
            number = number * len(self.digits) + self.index[part] + 1
        number = number * len(self.initials) + self.initials.index(cue[0])
        flags, form = divmod(number, len(FORMS))
        rank, flags = divmod(flags, 4)
        if rank < _ESCAPE:
            tail, head = divmod(rank, len(_HEADS))
            pattern = _HEADS[head] + "O" * tail
        else:
            rank -= _ESCAPE
            chars = []
            while rank:
                rank, n = divmod(rank - 1, len(_ROLES))
                chars.append(_ROLES[n])
            pattern = "".join(reversed(chars))
        if len(pattern) > MAX_CLAUSE or pattern.count("V") != 1 or "S" not in pattern:
            raise ValueError("Invalid clause structure.")
        return tuple(pattern), form, bool(flags & 1), bool(flags & 2)

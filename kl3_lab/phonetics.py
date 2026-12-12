"""Four reversible sound profiles. Stress and IPA are a display layer."""

from dataclasses import dataclass
from functools import cached_property
import hmac

from .syllabic import RootAlphabet


VOWELS = "aeiouy"
_ONSET = "bcdfghjklmnpqrstvwxz"


def _permitted(coda, onset):
    pair = {coda, onset}
    if coda == onset or pair <= set("czjs") or pair <= set("ptkgbd"):
        return False
    return not (pair.intersection("bdgjzv") and pair.intersection("pcxfstk"))


@dataclass(frozen=True)
class Reading:
    syllables: tuple[str, ...]
    stress: int
    ipa: str

    @property
    def marked(self):
        return "-".join(s.upper() if i == self.stress else s for i, s in enumerate(self.syllables))


@dataclass(frozen=True)
class Profile:
    id: str
    omitted: str
    codas: str
    y: str
    r: str
    q: str

    @cached_property
    def consonants(self):
        return _ONSET.replace(self.omitted, "")

    @cached_property
    def clusters(self):
        return tuple(a + b for a in self.codas for b in self.consonants if _permitted(a, b))

    @cached_property
    def alphabet(self):
        vc = tuple(v + c for v in VOWELS for c in self.consonants)
        vcc = tuple(v + pair for v in VOWELS for pair in self.clusters)
        return RootAlphabet(self.consonants, vc, vcc)

    @cached_property
    def phones(self):
        return str.maketrans({"c": "ʃ", "j": "ʒ", "q": self.q, "r": self.r, "y": self.y})

    def stress_index(self, syllables):
        if self.id == "initial":
            return 0
        if self.id == "penult":
            return len(syllables) - 2
        if self.id == "final":
            return len(syllables) - 1
        # A CVC syllable is heavy. With only open syllables stress the first.
        return next((i for i in reversed(range(len(syllables))) if len(syllables[i]) == 3), 0)

    def accepts(self, syllables):
        """Public constraints only. Does not check key-dependent rank or role."""
        if not syllables or len(syllables[-1]) != 2:
            return False
        if any(len(s) not in (2, 3) or s[0] not in self.consonants or s[1] not in VOWELS
               for s in syllables):
            return False
        return all(len(a) == 2 or a[-1] + b[0] in self.clusters
                   for a, b in zip(syllables, syllables[1:]))

    def read(self, form: str) -> Reading:
        """Pronounce an alphabetic KL3 word without using its English original."""
        syllables = split_syllables(form)
        if not self.accepts(syllables):
            raise ValueError("This word violates the sound profile.")
        stress = self.stress_index(syllables)
        ipa = ".".join(("ˈ" if i == stress else "") + s.translate(self.phones)
                       for i, s in enumerate(syllables))
        return Reading(syllables, stress, ipa)


def split_syllables(form):
    """Split an unseen spelling as CV(C) ... CV. Keep the final vowel audible."""
    if not isinstance(form, str) or not form.isascii() or not form.isalpha() or len(form) < 6:
        raise ValueError("Expected one phonetic KL3 word.")
    word = form.lower()
    parts = []
    i = 0
    while i < len(word):
        if i + 1 >= len(word) or word[i] not in _ONSET or word[i+1] not in VOWELS:
            raise ValueError("Invalid syllable.")
        closed = i + 3 < len(word) and word[i+2] in _ONSET and word[i+3] in _ONSET
        width = 3 if closed else 2
        parts.append(word[i:i+width])
        i += width
    return tuple(parts)


# Order is part of the v1 automatic profile selector.
PROFILES = {
    p.id: p for p in (
        Profile("initial", "x", "lrmnsptkfvbd", "ɨ", "ɾ", "j"),
        Profile("penult", "w", "lrmnsptkfxcz", "ɛ", "r", "ɲ"),
        Profile("final", "j", "lrmnptkbdgfs", "ɨ", "r", "j"),
        Profile("heavy", "h", "lrmnvzbdgjcs", "ɛ", "ɾ", "ɲ"),
    )
}


def select_profile(key: bytes, selection: str):
    if selection == "auto":
        index = hmac.digest(key, b"productive/phonetic/v1/profile", "sha256")[0] >> 6
        return tuple(PROFILES.values())[index]
    if selection not in PROFILES:
        raise ValueError("Choose auto, initial, penult, final or heavy.")
    return PROFILES[selection]

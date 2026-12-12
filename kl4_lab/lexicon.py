"""English word families and three ways to realise a finite verb."""

import hmac
from itertools import product
from typing import NamedTuple

from kl3_lab.language import _language_key, _permutation
from kl3_lab.phonetics import PROFILES, VOWELS, Reading
from kl3_lab.syllabic import SyllabicRoots
from open_vocabulary import OpenVocabulary

from .derivation import KINDS, derive
from .grammar import Cues, Grammar, NUMBERS, TENSES, pick


class Verb(NamedTuple):
    lemma: str
    tense: str
    number: str
    negative: bool = False


class Lexicon:
    """Same roots across controlled model comparisons for a fixed passphrase."""

    def __init__(self, passphrase: str, *, model: str = "auto"):
        key = hmac.digest(_language_key(passphrase), b"kl4/v1", "sha256")
        self.grammar = Grammar.generate(key, model)
        self.profile = pick(key, "profile", tuple(PROFILES.values()))
        self._roots = SyllabicRoots(key, self.profile.alphabet, b"kl4/v1/roots")
        self._literal = OpenVocabulary(hmac.digest(key, b"mixed", "sha256"))
        syllables = _permutation(key, b"digits", self.profile.alphabet.vc)
        # Root groups are VC, while free particles and suffixes must be CV.
        syllables = [s[::-1] for s in syllables]
        vowels = "".join(_permutation(key, b"vowels", VOWELS))
        self.cues = Cues(vowels, syllables)
        self.theme = vowels[0]
        # A single final vowel suffices for common words. The sixth vowel
        # signals a two-syllable ending and makes the reverse split unambiguous.
        self._kinds = dict(zip(("base", "plural", "past", "ing", "third"), vowels[:5]))
        extended = (self.theme + s for s in syllables if s[-1] == vowels[5])
        other_kinds = [k for k in KINDS if k not in self._kinds]
        self._kinds.update(zip(other_kinds, extended))
        self._from_kind = {value: kind for kind, value in self._kinds.items()}

        # A finite verb must not accidentally equal a longer derivative of
        # the same stem, even before the receiver reads its syntactic role.
        used = {s[-2:] for s in self._kinds.values() if len(s) == 3}
        markers = _permutation(key, b"inflection", [s for s in syllables if s not in used])
        axes = (NUMBERS, TENSES) if self.grammar.number_first else (TENSES, NUMBERS)
        self._markers = {}
        for i, (tense, number, neg) in enumerate(product(TENSES, NUMBERS, (False, True))):
            if neg and not self.grammar.polarity_agreement:
                continue
            features = (number, tense) if self.grammar.number_first else (tense, number)
            a, b = (axis.index(value) for axis, value in zip(axes, features))
            extra = (markers[6],) if neg else ()
            if self.grammar.model == "fusional":
                # One arbitrary syllable for a whole bundle of categories.
                marker = (self.theme + markers[7+i],)
            elif self.grammar.model == "agglutinative":
                marker = (vowels[a] + markers[3+b] + "".join(extra),)
            else:
                marker = (self.theme, markers[a], markers[3+b]) + extra
            self._markers[tense, number, neg] = marker
        self._features = {marker: features for features, marker in self._markers.items()}

    def stem(self, lemma: str) -> str:
        """Return the shared consonant-final stem, without grammatical vowels."""
        return self._roots.encode(lemma)

    def encode_word(self, lemma: str, kind: str = "base") -> str:
        if kind not in KINDS:
            raise ValueError("Unknown word formation rule.")
        return self.stem(lemma) + self._kinds[kind]

    def decode_word(self, word: str) -> tuple[str, str]:
        if (not isinstance(word, str) or not word.isascii() or not word.isalpha()
                or not word.islower() or len(word) < 6):
            raise ValueError("Expected one lowercase lexical word.")
        width = 1 if word[-1] in self._from_kind else 3
        if word[-width:] not in self._from_kind:
            raise ValueError("Unknown derivative.")
        return self._roots.decode(word[:-width]), self._from_kind[word[-width:]]

    def family(self, lemma: str):
        return {k: (derive(lemma, k), self.encode_word(lemma, k)) for k in KINDS}

    def encode_verb(self, lemma: str, tense: str, number: str, *, negative: bool = False) -> str:
        """Encode the features marked on the verb. Negative agreement is optional by key."""
        marker = self._markers.get((tense, number, negative))
        if marker is None:
            raise ValueError("Unsupported tense, number or polarity agreement.")
        root = self.stem(lemma) + marker[0]
        particles = marker[1:]
        parts = (*particles, root) if self.grammar.particles_first else (root, *particles)
        return " ".join(parts)

    def decode_verb(self, text: str) -> Verb:
        if not isinstance(text, str) or not text or not text.isascii():
            raise ValueError("Expected a KL4 verb.")
        parts = text.split(" ")
        root = parts.pop(-1 if self.grammar.particles_first else 0)
        if self.grammar.model == "analytic":
            width = 1
        else:
            width = 5 if (root[-5:],) in self._features else 3
        features = self._features.get((root[-width:], *parts))
        if features is None:
            raise ValueError("Invalid verb markers.")
        return Verb(self._roots.decode(root[:-width]), *features)

    def pronounce(self, text: str) -> list[Reading]:
        """Read lexical forms, free particles and the vowel-initial recovery cue."""
        readings = []
        for word in text.lower().split():
            word = word.replace("'", "").replace("’", "")
            if word in self.cues.index:
                readings.append(Reading((word,), 0, "ˈ" + word.translate(self.profile.phones)))
            elif word and word[0] in self.cues.initials:
                self.cues.decode(word)
                parts = (word[0],) + tuple(word[i:i+2] for i in range(1, len(word), 2))
                stress = max(0, self.profile.stress_index(parts))
                ipa = ".".join(("ˈ" if i == stress else "") + s.translate(self.profile.phones)
                               for i, s in enumerate(parts))
                readings.append(Reading(parts, stress, ipa))
            else:
                readings.append(self.profile.read(word))
        return readings

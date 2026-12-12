"""Reversible KL3 forms for unseen lemmas, including explicit analyses."""

import hmac
import string

from language_rules import SYLLABLES
from spelling import Spelling

from .language import ROLES, _Translation, _language_key, _permutation
from .morphology import Analysis, _check_word, analyse, paradigm


def _case(word):
    if word.isascii() and word.isalpha():
        if word.islower():
            return str.lower
        if word.isupper():
            return str.upper
        if word.istitle():
            return str.capitalize
    return None


class ProductiveKL3(_Translation):
    """One spelling for both known and novel lemmas, with a final role marker.

    The optional SIV experiment protects only the lemma. Equal roots and roles
    remain visible, and the marking and word order are unauthenticated.
    """

    def __init__(self, passphrase: str, *, siv: bool = False, syllabic: bool = False,
                 phonetic: str | None = None):
        if sum((bool(siv), bool(syllabic), phonetic is not None)) > 1:
            raise ValueError("Select only one root format.")
        key = _language_key(passphrase)
        super().__init__(key)
        self._sealed = None
        self._syllabic = None
        self.profile = None
        if phonetic is not None:
            from .phonetics import select_profile
            from .syllabic import SyllabicRoots, VOWELS

            self.profile = select_profile(key, phonetic)
            label = b"productive/phonetic/v1/" + self.profile.id.encode("ascii")
            self._syllabic = SyllabicRoots(key, self.profile.alphabet, label + b"/roots")
            # Use five common vowels for the marker, keeping it distinct from y.
            self._suffixes = dict(zip(ROLES, _permutation(key, label + b"/roles", VOWELS)))
        elif syllabic:
            from .syllabic import SyllabicRoots, VOWELS

            self._syllabic = SyllabicRoots(key)
            markers = _permutation(key, b"productive/v1/syllabic/roles", VOWELS)
            self._suffixes = dict(zip(ROLES, markers))
        elif siv:
            subkey = hmac.digest(key, b"productive/v1/siv", "sha256")
            self._sealed = Spelling(subkey)
        else:
            sounds = _permutation(key, b"productive/v1/letters", SYLLABLES)
            self._letters = dict(zip(string.ascii_lowercase, sounds))
            self._reverse = {sound: char for char, sound in self._letters.items()}
        self._roles = {marker: role for role, marker in self._suffixes.items()}
        self.marker_size = len(self._suffixes["base"])

    def _root(self, lemma):
        if self._syllabic:
            return self._syllabic.encode(lemma)
        if self._sealed:
            # Only a-z are allowed in lemmas, so this padding is reversible.
            padded = lemma + "\0" * (-len(lemma) % 8)
            return "i" + self._sealed.encode(padded)
        return "".join(self._letters[c] for c in lemma)

    def _lemma(self, root):
        if self._syllabic:
            return self._syllabic.decode(root)
        if self._sealed:
            if not root.startswith("ia"):
                raise ValueError("Expected a KL3 SIV root.")
            padded = self._sealed.decode(root[1:])
            lemma = padded.rstrip("\0")
            _check_word(lemma)
            if len(padded) - len(lemma) != -len(lemma) % 8:
                raise ValueError("Noncanonical lemma padding.")
            return lemma
        try:
            return "".join(self._reverse[root[i:i+2]] for i in range(0, len(root), 2))
        except KeyError as error:
            raise ValueError("Unknown lemma syllable.") from error

    def encode_form(self, lemma: str, role: str) -> str:
        """Specify the intended reading, even when the surface word is ambiguous."""
        _check_word(lemma)
        if role not in self._suffixes:
            raise ValueError("Expected base, past, ing or third.")
        return self._root(lemma) + self._suffixes[role]

    def decode_form(self, form: str) -> Analysis:
        """Recover the sender's lemma and role from a single lowercase form."""
        _check_word(form)
        marker = form[-self.marker_size:]
        if len(form) < 4 or marker not in self._roles:
            raise ValueError("Invalid productive KL3 form.")
        return Analysis(self._lemma(form[:-self.marker_size]), self._roles[marker])

    def _word(self, token: str) -> str:
        case = _case(token)
        if case is None:
            return super()._word(token)
        return case(self.encode_form(*analyse(token.lower())))

    def _read_word(self, form: str) -> str:
        if form.startswith("a"):
            return super()._read_word(form)
        case = _case(form)
        if case is None:
            raise ValueError("Invalid productive KL3 capitalization.")
        lemma, role = self.decode_form(form.lower())
        # Regenerate from the encoded analysis. Guessing again would lose the
        # sender's choice when two lemmas give the same surface spelling.
        word = case(getattr(paradigm(lemma), role))
        if _case(word) is not case:
            raise ValueError("Noncanonical productive KL3 capitalization.")
        return word

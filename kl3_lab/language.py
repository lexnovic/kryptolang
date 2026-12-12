"""Reversible, intentionally structure-revealing language for the KL3 lab."""

import csv
from functools import lru_cache
import hashlib
import hmac
from itertools import product
from pathlib import Path
from typing import NamedTuple

from language_rules import SYLLABLES, join_text, split_text
from open_vocabulary import OpenVocabulary


_DATA = Path(__file__).resolve().parents[1] / "data" / "kl3_verbs_v1.tsv"
ROLES = ("base", "past", "ing", "third")


class Verb(NamedTuple):
    base: str
    past: str
    ing: str
    third: str
    kind: str

    def forms(self):
        return zip(ROLES, self[:4], strict=True)


@lru_cache(maxsize=1)
def verbs() -> tuple[Verb, ...]:
    """Validate the closed, balanced v1 sample before constructing any tables."""
    with _DATA.open(encoding="ascii", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t")
        if next(rows, []) != list(Verb._fields):
            raise ValueError("Unexpected KL3 corpus header.")
        corpus = tuple(Verb(*row) for row in rows)
    if any(sum(v.kind == kind for v in corpus) != 50 for kind in ("regular", "irregular")):
        raise ValueError("KL3 v1 requires 50 regular and 50 irregular verbs.")
    forms = {word for v in corpus for _, word in v.forms()}
    if len(corpus) != 100 or len(forms) != 400 or not all(w.isalpha() and w.islower() for w in forms):
        raise ValueError("KL3 v1 requires 400 distinct lowercase ASCII spellings.")
    return corpus


def _permutation(key, label, alphabet):
    subkey = hmac.digest(key, label, "sha256")
    return sorted(alphabet, key=lambda s: hmac.digest(subkey, s.encode("ascii"), "sha256"))


def _language_key(passphrase):
    if not isinstance(passphrase, str) or not passphrase.strip():
        raise ValueError("A non-empty passphrase is required.")
    return hashlib.scrypt(
        passphrase.encode("utf-8", errors="surrogatepass"),
        salt=b"kryptolang/kl3-lab/v1", n=2**15, r=8, p=1,
        maxmem=128 * 1024**2, dklen=32,
    )


class _Translation:
    """Block order, grammatical markers and literal spelling shared by the lab."""

    def __init__(self, key):
        self._suffixes = dict(zip(ROLES, _permutation(key, b"roles", SYLLABLES)))
        self._fallback = OpenVocabulary(hmac.digest(key, b"fallback", "sha256"))

    def _word(self, token: str) -> str:
        return "a" + self._fallback.encode(token)

    def _read_word(self, form: str) -> str:
        if not form.startswith("a"):
            raise ValueError("Unknown KL3 form.")
        token = self._fallback.decode(form[1:])
        if self._word(token) != form:
            raise ValueError("Noncanonical KL3 spelling.")
        return token

    def translate(self, text: str) -> str:
        if not isinstance(text, str):
            raise ValueError("text must be a string.")
        words = [self._word(token) for token in split_text(text)]
        return " ".join(self._fallback.grammar.encode_order(words))

    def translate_back(self, body: str) -> str:
        if not isinstance(body, str) or not body.isascii():
            raise ValueError("Expected ASCII KL3 words.")
        forms = body.split(" ") if body else []
        tokens = [self._read_word(form) for form in self._fallback.grammar.decode_order(forms)]
        text = join_text(tokens)
        if split_text(text) != tokens:
            raise ValueError("Invalid KL3 token boundaries.")
        return text


class KL3(_Translation):
    """Assign a two-syllable root per lemma and a shared syllable per role.

    Both participants need the same v1 corpus, passphrase and mark_base setting.
    No confidentiality or authentication is provided by this translation.
    """

    def __init__(self, passphrase: str, *, mark_base: bool = True):
        key = _language_key(passphrase)
        super().__init__(key)
        roots = _permutation(key, b"roots", (a + b for a, b in product(SYLLABLES, repeat=2)))
        if not mark_base:
            self._suffixes["base"] = ""
        self._encode = {}
        self._decode = {}
        for verb, root in zip(verbs(), roots):
            for role, word in verb.forms():
                form = root + self._suffixes[role]
                for case in (str.lower, str.capitalize, str.upper):
                    self._encode[case(word)] = case(form)
                    self._decode[case(form)] = case(word)

    def _word(self, token: str) -> str:
        if token in self._encode:
            return self._encode[token]
        return super()._word(token)

    def _read_word(self, form: str) -> str:
        if form in self._decode:
            return self._decode[form]
        return super()._read_word(form)

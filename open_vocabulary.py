"""Reversible word formation for the open kl2 language."""

import hmac
from itertools import product

from language_rules import grammar_for


class OpenVocabulary:
    def __init__(self, language_key: bytes):
        self.grammar = grammar_for(language_key)
        sound_key = hmac.digest(language_key, b"syllables", "sha256")
        outer, inner = "ptksmnlrbdfgvz", "aeiou"
        if sound_key[0] & 1:
            outer, inner = inner, outer
        candidates = ("".join(letters) for letters in product(outer, inner, outer))
        syllables = sorted(candidates, key=lambda s: hmac.digest(sound_key, s.encode("ascii"), "sha256"))

        # A byte and its syllable have the same rank in their respective
        # alphabets. Concatenation preserves length, order and leading zeroes.
        self._byte_forms = syllables[:256]
        for byte in range(ord("A"), ord("Z") + 1):
            self._byte_forms[byte] = self._byte_forms[byte + 32].upper()
        self._endings = {"ed": syllables[256], "ing": syllables[257]}
        self._endings.update({s.upper(): form.upper() for s, form in self._endings.items()})

        self._read = {form: bytes([byte]) for byte, form in enumerate(self._byte_forms)}
        self._read.update({form: s.encode("ascii") for s, form in self._endings.items()})

    def encode(self, token: str) -> str:
        end = len(token)
        endings = []
        if token.isascii() and token.isalpha():
            # Peeling repeated endings keeps the spelling of an existing
            # stem stable even when that stem itself ends in "ed" or "ing".
            while True:
                for suffix, form in self._endings.items():
                    if end - len(suffix) >= 2 and token.endswith(suffix, 0, end):
                        endings.append(form)
                        end -= len(suffix)
                        break
                else:
                    break
        stem = token[:end].encode("utf-8", errors="surrogatepass")
        return "".join(self._byte_forms[byte] for byte in stem) + "".join(reversed(endings))

    def decode(self, form: str) -> str:
        if not form or len(form) % 3:
            raise ValueError("Invalid kl2 word length.")
        try:
            data = b"".join(self._read[form[i:i + 3]] for i in range(0, len(form), 3))
            token = data.decode("utf-8", errors="surrogatepass")
        except (KeyError, UnicodeDecodeError) as error:
            raise ValueError("Invalid kl2 word.") from error
        if self.encode(token) != form:
            raise ValueError("Noncanonical kl2 word.")
        return token

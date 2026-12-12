"""Reversible, key-dependent spelling for tokens outside the shared word list."""

import base64
import binascii
import hmac
import string

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESSIV

from language_rules import SYLLABLES, build_shared_lexicon


_BASE32 = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
_TO_SYLLABLE = dict(zip(_BASE32, SYLLABLES))
_FROM_SYLLABLE = dict(zip(SYLLABLES, _BASE32))
_SYMBOLS = (
    tuple(string.punctuation + string.whitespace + string.digits + "«»“”‘’„‚–—…№")
    + ("\r\n", "\n\n", "  ", "    ", "\u00a0", "\u202f", "...")
)
_CONTEXT = b"kryptolang/spelling/v1"


class Spelling:
    def __init__(self, language_key: bytes):
        siv_key = hmac.digest(language_key, _CONTEXT + b"/aes-siv", "sha512")
        self._cipher = AESSIV(siv_key)
        symbol_key = hmac.digest(language_key, _CONTEXT + b"/symbols", "sha256")
        roots = build_shared_lexicon(_SYMBOLS, symbol_key)
        self._symbols = {token: "i" + root for token, root in roots.items()}
        self._reverse_symbols = {form: token for token, form in self._symbols.items()}

    def encode(self, token: str) -> str:
        if not isinstance(token, str):
            raise ValueError("Token must be a string")
        if token in self._symbols:
            return self._symbols[token]
        data = token.encode("utf-8", errors="surrogatepass")
        cipher = self._cipher.encrypt(data, [_CONTEXT])
        digits = base64.b32encode(cipher).rstrip(b"=")
        return "a" + "".join(_TO_SYLLABLE[digit] for digit in digits)

    def decode(self, form: str) -> str:
        if not isinstance(form, str):
            raise ValueError("Spelling must be a string")
        if form in self._reverse_symbols:
            return self._reverse_symbols[form]
        if not form.startswith("a") or len(form) % 2 == 0:
            raise ValueError("Invalid token spelling")
        try:
            digits = bytes(_FROM_SYLLABLE[form[i:i + 2]] for i in range(1, len(form), 2))
            cipher = base64.b32decode(digits + b"=" * (-len(digits) % 8))
            if len(cipher) < 16:  # Every AES-SIV ciphertext includes a 16-byte tag.
                raise ValueError("Invalid token spelling")
            if base64.b32encode(cipher).rstrip(b"=") != digits:
                raise ValueError("Noncanonical token spelling")
            data = self._cipher.decrypt(cipher, [_CONTEXT])
            token = data.decode("utf-8", errors="surrogatepass")
        except (KeyError, binascii.Error, InvalidTag, UnicodeDecodeError) as error:
            raise ValueError("Invalid token spelling") from error
        if token in self._symbols:
            raise ValueError("Noncanonical token spelling")
        return token

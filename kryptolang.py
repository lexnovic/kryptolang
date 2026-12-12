"""A shared keyed vocabulary with a lossless, self-contained message format."""

import base64
import binascii
import csv
from functools import cached_property, lru_cache
import hashlib
import hmac
import os
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from language_rules import (
    build_shared_lexicon, grammar_for, join_text, split_text,
)
from open_vocabulary import OpenVocabulary
from spelling import Spelling


VOCABULARY_SIZES = (100, 215, 1_000, 10_000)
_FORMAT = "kl1"
_OPEN_FORMAT = "kl2"
_DATA = Path(__file__).with_name("data") / "vocabulary_en_v1.txt"


@lru_cache(maxsize=1)
def _inventory():
    entries = tuple(_DATA.read_text(encoding="utf-8").splitlines())
    if len(entries) != 10_000 or len(set(entries)) != len(entries):
        raise RuntimeError("The kl1 vocabulary file is incomplete or contains duplicates.")
    return entries


def _check_size(size):
    if type(size) is not int or size not in VOCABULARY_SIZES:
        raise ValueError("vocabulary_size must be 100, 215, 1000 or 10000.")


@lru_cache(maxsize=1)
def _historical_1950():
    with _DATA.with_name("swadesh_1950_215.tsv").open(encoding="utf-8", newline="") as source:
        words = tuple(row["headword"] for row in csv.DictReader(source, delimiter="\t"))
    if len(words) != 215 or len(set(words)) != 215:
        raise RuntimeError("The historical 1950 vocabulary must contain 215 entries.")
    return words


def _shared_form(token, base):
    """Regular English capitalization changes only the case of the generated word."""
    lower = token.lower()
    root = base.get(lower)
    if root is None:
        return None
    if token == lower:
        return root
    if token == lower.capitalize():
        return root.capitalize()
    if token == lower.upper():
        return root.upper()
    return None


def _b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(value):
    try:
        raw = base64.b64decode(value + "=" * (-len(value) % 4), altchars=b"-_", validate=True)
    except (ValueError, binascii.Error) as error:
        raise ValueError("Invalid packet encoding.") from error
    if _b64(raw) != value:
        raise ValueError("Invalid packet encoding.")
    return raw


class Kryptolang:
    def __init__(self, passphrase: str, vocabulary_size: int | None = None):
        if not isinstance(passphrase, str) or not passphrase.strip():
            raise ValueError("A non-empty passphrase is required.")
        if vocabulary_size is not None:
            _check_size(vocabulary_size)
        self.vocabulary_size = vocabulary_size
        master = hashlib.scrypt(
            passphrase.encode("utf-8", errors="surrogatepass"),
            salt=b"kryptolang/kl1/shared-language", n=2**15, r=8, p=1,
            maxmem=128 * 1024**2, dklen=32,
        )
        self._language_key = hmac.digest(master, b"language", "sha256")
        self._envelope_key = hmac.digest(master, b"envelope", "sha256")
        # Retain the original passphrase KDF for kl1 interoperability and
        # separate the kl2 language and packet keys with versioned labels.
        self._open_language_key = hmac.digest(master, b"kryptolang/kl2/language", "sha256")
        self._open_packet_key = hmac.digest(master, b"kryptolang/kl2/packet", "sha256")
        self._bases = {}

    @cached_property
    def _open_words(self):
        return OpenVocabulary(self._open_language_key)

    @cached_property
    def _spelling(self):
        return Spelling(self._language_key)

    @cached_property
    def _profile_grammar(self):
        return grammar_for(self._language_key)

    @property
    def grammar(self):
        return self._open_words.grammar if self.vocabulary_size is None else self._profile_grammar

    def _base(self, size):
        if size not in self._bases:
            if size == 215:
                # The 1950 list and the 1955 list overlap. Both share the same
                # keyed spellings in the expanded inventory, even at collisions.
                expanded = self._base(1_000)
                self._bases[size] = {word: expanded[word] for word in _historical_1950()}
            else:
                self._bases[size] = build_shared_lexicon(_inventory()[:size], self._language_key)
        return self._bases[size]

    @property
    def base_lexicon(self) -> dict[str, str]:
        """Return the fixed vocabulary of an explicitly selected kl1 profile."""
        if self.vocabulary_size is None:
            raise ValueError("kl2 has an open vocabulary. Use build_lexicon(text) for the words in a message.")
        return dict(self._base(self.vocabulary_size))

    def _message_vocabulary(self, tokens, size):
        if size is None:
            return {token: self._open_words.encode(token) for token in dict.fromkeys(tokens)}
        base = self._base(size)
        return {
            token: _shared_form(token, base) or self._spelling.encode(token)
            for token in dict.fromkeys(tokens)
        }

    def build_lexicon(self, text: str) -> dict[str, str]:
        """Return just the forms used in this text, including new words."""
        if not isinstance(text, str):
            raise ValueError("text must be a string.")
        return self._message_vocabulary(split_text(text), self.vocabulary_size)

    def translate(self, text: str) -> str:
        """Write the message entirely as artificial words, without any metadata."""
        if not isinstance(text, str):
            raise ValueError("text must be a string.")
        tokens = split_text(text)
        dictionary = self._message_vocabulary(tokens, self.vocabulary_size)
        return " ".join(self.grammar.encode_order([dictionary[t] for t in tokens]))

    def _read_profile_forms(self, encoded, size):
        base = self._base(size)
        reverse = {root: word for word, root in base.items()}
        decoded = {}
        for form in dict.fromkeys(encoded):
            root = form.lower()
            if root in reverse:
                token = reverse[root]
                if form != root:
                    token = token.upper() if form.isupper() else token.capitalize()
                    if _shared_form(token, base) != form:
                        raise ValueError("Unrecognized capitalization in Kryptolang word.")
            else:
                token = self._spelling.decode(form)
            decoded[form] = token
        return decoded

    def _read_language(self, body, size):
        if not isinstance(body, str) or not body.isascii():
            raise ValueError("Expected Kryptolang words separated by single spaces.")
        encoded = body.split(" ") if body else []
        if size is None:
            decoded = {form: self._open_words.decode(form) for form in dict.fromkeys(encoded)}
            grammar = self._open_words.grammar
        else:
            decoded = self._read_profile_forms(encoded, size)
            grammar = self._profile_grammar
        tokens = [decoded[word] for word in grammar.decode_order(encoded)]
        if size is None and split_text(join_text(tokens)) != tokens:
            raise ValueError("Invalid kl2 token boundaries.")
        return tokens, {token: form for form, token in decoded.items()}

    def translate_back(self, body: str) -> str:
        """Read bare artificial text using this language's rules."""
        return join_text(self._read_language(body, self.vocabulary_size)[0])

    def _tag(self, header, body):
        message = _FORMAT.encode("ascii") + b"\0" + header + body.encode("ascii")
        return hmac.digest(self._envelope_key, message, "sha256")

    def encrypt(self, text: str) -> str:
        """Seal the kl2 translation or authenticate an explicit kl1 profile."""
        body = self.translate(text)
        if self.vocabulary_size is None:
            nonce = os.urandom(12)
            sealed = AESGCM(self._open_packet_key).encrypt(
                nonce, body.encode("ascii"), _OPEN_FORMAT.encode("ascii")
            )
            return _OPEN_FORMAT + "." + _b64(nonce + sealed)
        header = self.vocabulary_size.to_bytes(2, "big") + os.urandom(16)
        return ".".join((_FORMAT, _b64(header + self._tag(header, body)), body))

    def _open(self, packet):
        if not isinstance(packet, str):
            raise ValueError("The packet must be a string.")
        if packet.startswith(_OPEN_FORMAT + "."):
            raw = _unb64(packet[len(_OPEN_FORMAT) + 1:])
            if len(raw) < 12 + 16:
                raise ValueError("Incomplete kl2 packet.")
            try:
                body = AESGCM(self._open_packet_key).decrypt(
                    raw[:12], raw[12:], _OPEN_FORMAT.encode("ascii")
                )
            except InvalidTag as error:
                raise ValueError("Incorrect key or damaged packet.") from error
            return self._read_language(body.decode("ascii"), None)
        parts = packet.split(".", 2)
        if len(parts) != 3 or parts[0] != _FORMAT or not parts[2].isascii():
            raise ValueError("Unsupported or malformed Kryptolang packet.")
        _, capsule, body = parts
        if len(capsule) != 67:
            raise ValueError("Invalid packet header.")
        raw = _unb64(capsule)
        if len(raw) != 50:
            raise ValueError("Invalid packet header.")
        header, tag = raw[:18], raw[18:]
        if not hmac.compare_digest(self._tag(header, body), tag):
            raise ValueError("Incorrect key or damaged packet.")
        size = int.from_bytes(header[:2], "big")
        _check_size(size)
        return self._read_language(body, size)

    def decrypt(self, ciphertext: str) -> str:
        return join_text(self._open(ciphertext)[0])

    def recover_lexicon(self, ciphertext: str) -> dict[str, str]:
        """Recover exactly the dictionary used by the sender from the packet."""
        return self._open(ciphertext)[1]

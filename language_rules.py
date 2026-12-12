"""Reversible tokenization, vocabulary generation, and word order for Kryptolang."""

import hmac
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass


_TOKEN = re.compile(r"\w+|\s+|[^\w\s]+")
_WORD = re.compile(r"\w+")
SYLLABLES = tuple(c + v for c in "ptksmnlr" for v in "aeiu")


def split_text(text: str) -> list[str]:
    """Keep punctuation and exact whitespace; adjacent words imply one ASCII space."""
    parts = _TOKEN.findall(text)
    tokens = []
    for i, part in enumerate(parts):
        if (
            part == " "
            and 0 < i < len(parts) - 1
            and _WORD.fullmatch(parts[i - 1])
            and _WORD.fullmatch(parts[i + 1])
        ):
            continue
        tokens.append(part)
    return tokens


def join_text(tokens: Iterable[str]) -> str:
    parts = []
    previous_word = False
    for token in tokens:
        is_word = _WORD.fullmatch(token) is not None
        if previous_word and is_word:
            parts.append(" ")
        parts.append(token)
        previous_word = is_word
    return "".join(parts)


def _collision_suffix(number: int) -> str:
    """Bijective base 32: zero is empty, 1..32 are one extra syllable each."""
    syllables = []
    while number:
        number, index = divmod(number - 1, len(SYLLABLES))
        syllables.append(SYLLABLES[index])
    return "".join(reversed(syllables))


def build_shared_lexicon(entries_in_rank_order: Iterable[str], key: bytes) -> dict[str, str]:
    """Assign roots in catalogue order, preserving earlier entries on expansion."""
    lexicon = {}
    root_counts: dict[str, int] = {}
    for token in entries_in_rank_order:
        if token in lexicon:
            continue
        token_bytes = token.encode("utf-8", errors="surrogatepass")
        digest = hmac.digest(key, b"kryptolang/shared/v1\0" + token_bytes, "sha256")
        root = "".join(SYLLABLES[byte % len(SYLLABLES)] for byte in digest[:3])
        # Roots have a fixed width. Only members of the same root group need
        # additional syllables, even when a vocabulary exceeds 32**3 entries.
        index = root_counts.get(root, 0)
        lexicon[token] = root + _collision_suffix(index)
        root_counts[root] = index + 1
    return lexicon


@dataclass(frozen=True)
class Grammar:
    block_size: int
    rotation: int
    reverse: bool

    def encode_order(self, words: Sequence[str]) -> list[str]:
        """Rotate each block left, then optionally reverse it."""
        encoded = []
        for i in range(0, len(words), self.block_size):
            block = list(words[i : i + self.block_size])
            shift = self.rotation % len(block)
            block = block[shift:] + block[:shift]
            if self.reverse:
                block.reverse()
            encoded.extend(block)
        return encoded

    def decode_order(self, words: Sequence[str]) -> list[str]:
        """Undo reversal, then rotate right by the matching block-local shift."""
        decoded = []
        for i in range(0, len(words), self.block_size):
            block = list(words[i : i + self.block_size])
            if self.reverse:
                block.reverse()
            shift = self.rotation % len(block)
            decoded.extend(block[-shift:] + block[:-shift])
        return decoded


def grammar_for(key: bytes) -> Grammar:
    digest = hmac.digest(key, b"kryptolang/grammar/v1", "sha256")
    block_size = 3 + digest[0] % 4
    rotation = 1 + digest[1] % (block_size - 1)
    return Grammar(block_size, rotation, bool(digest[2] & 1))

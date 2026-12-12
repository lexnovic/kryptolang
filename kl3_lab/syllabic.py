"""Short, reversible KL3 root spelling for the language experiment."""

import hmac
from math import isqrt
import string


VOWELS = "aeiou"
_CONSONANTS = "bcdfghjklmnprstvwyz"
_CODAS = "bdgklmnprstf"
_BLOCK = 64

# After the initial consonant a root consists of VC or VCC groups. Each
# following vowel (including the role marker) starts the next syllable nucleus.
_VC = tuple(v + c for v in VOWELS for c in _CONSONANTS)
_VCC = tuple(v + d + c for v in VOWELS for d in _CODAS for c in _CONSONANTS)


def _capacities():
    """Count legal tails and find a common root width for each source length."""
    tails = [1, 0, len(_VC)]
    widths = [0]
    required = 0
    for _ in range(_BLOCK):
        # Bijective base 26 numbers all nonempty strings starting at one.
        required = 26 * (required + 1)
        while len(tails) < 5 or isqrt(len(_CONSONANTS) * tails[-1]) ** 2 < required:
            tails.append(len(_VC) * tails[-2] + len(_VCC) * tails[-3])
        widths.append(len(tails))
    return tuple(tails), tuple(widths)


_TAILS, _MIN_WIDTHS = _capacities()
# Including the final role vowel, group common spellings into 6, 8 and 10
# letters. Longer spellings use the minimum width that holds the whole class.
_WIDTHS = tuple(w + 1 if w in (6, 8) else w for w in _MIN_WIDTHS)
_WIDTH_SET = frozenset(_WIDTHS[1:])


def minimum_length(lemma):
    """Control for the study: total letters before grouping adjacent widths."""
    full, rest = divmod(len(lemma) - 1, _BLOCK)
    return full * (_MIN_WIDTHS[-1] + 1) + _MIN_WIDTHS[rest + 1] + 1


class RootAlphabet:
    """Rank and unrank legal roots without changing KL3's length classes."""

    def __init__(self, consonants, vc, vcc):
        self.consonants = consonants
        self.vc = vc
        self.vcc = vcc
        self.index = {s: i for group in (consonants, vc, vcc) for i, s in enumerate(group)}
        self.tails = [1, 0, len(vc)]
        while len(self.tails) < _WIDTHS[-1]:
            self.tails.append(len(vc) * self.tails[-2] + len(vcc) * self.tails[-3])
        self.radices = {w: isqrt(len(consonants) * self.tails[w - 1]) for w in _WIDTH_SET}
        for n, width in enumerate(_WIDTHS[1:], 1):
            required = (26 ** (n + 1) - 26) // 25
            if self.radices[width] ** 2 < required or self.radices[width].bit_length() > 160:
                raise ValueError(f"Unsupported root capacity for {n} letters.")

    def render(self, rank, width):
        """Unrank a root by counting all shorter branches before each VCC."""
        rank, initial = divmod(rank, len(self.consonants))
        result = [self.consonants[initial]]
        left = width - 1
        while left:
            split = len(self.vc) * self.tails[left - 2]
            if rank < split:
                group = self.vc
                left -= 2
            else:
                group = self.vcc
                rank -= split
                left -= 3
            index, rank = divmod(rank, self.tails[left])
            result.append(group[index])
        return "".join(result)

    def rank(self, root):
        if len(root) not in _WIDTH_SET or root[0] not in self.consonants:
            raise ValueError("Invalid syllabic root.")
        pos = 1
        rank = 0
        while pos < len(root):
            left = len(root) - pos
            size = 3 if left >= 3 and root[pos + 2] in self.consonants else 2
            group = root[pos:pos + size]
            if len(group) != size or group not in self.index:
                raise ValueError("Invalid syllable group.")
            if size == 3:
                rank += len(self.vc) * self.tails[left - 2]
            rank += self.index[group] * self.tails[left - size]
            pos += size
        return rank * len(self.consonants) + self.index[root[0]]


_ORIGINAL = RootAlphabet(_CONSONANTS, _VC, _VCC)


class SyllabicRoots:
    """Permute whole spelling ranks instead of assigning syllables to letters."""

    def __init__(self, key, alphabet=_ORIGINAL, label=b"productive/v1/syllabic/roots"):
        self._alphabet = alphabet
        self._key = hmac.digest(key, label, "sha256")

    def _shuffle(self, rank, width, reverse=False):
        # An experimental Feistel permutation on a square subset of the legal
        # ranks. Each round is undone by subtraction with the same right half.
        radix = self._alphabet.radices[width]
        a, b = divmod(rank, radix)
        if a >= radix:
            raise ValueError("Unused syllabic rank.")
        if reverse:
            a, b = b, a
        for i in (reversed(range(8)) if reverse else range(8)):
            # RootAlphabet checks that every half-rank fits in 20 bytes.
            data = bytes((width, i)) + b.to_bytes(20, "big")
            delta = int.from_bytes(hmac.digest(self._key, data, "sha256"), "big")
            a, b = b, (a - delta if reverse else a + delta) % radix
        return b * radix + a if reverse else a * radix + b

    def _encode_block(self, word):
        number = 0
        for c in word:
            number = number * 26 + ord(c) - ord("a") + 1
        width = _WIDTHS[len(word)]
        return self._alphabet.render(self._shuffle(number - 1, width), width)

    def _decode_block(self, root):
        number = self._shuffle(self._alphabet.rank(root), len(root), reverse=True) + 1
        letters = []
        while number:
            number, index = divmod(number - 1, 26)
            letters.append(string.ascii_lowercase[index])
        if len(letters) > _BLOCK or _WIDTHS[len(letters)] != len(root):
            raise ValueError("Noncanonical syllabic root.")
        return "".join(reversed(letters))

    def encode(self, lemma):
        if not lemma or any(c not in string.ascii_lowercase for c in lemma):
            raise ValueError("Expected a lowercase ASCII lemma.")
        # Bound table size and integer arithmetic even for very long tokens.
        return "a".join(self._encode_block(lemma[i:i + _BLOCK])
                        for i in range(0, len(lemma), _BLOCK))

    def decode(self, root):
        width = _WIDTHS[-1]
        blocks = []
        for start in range(0, len(root), width + 1):
            if start and root[start - 1] != "a":
                raise ValueError("Invalid syllabic block separator.")
            blocks.append(self._decode_block(root[start:start + width]))
        if not blocks or len(root) % (width + 1) == 0:
            raise ValueError("Missing syllabic block.")
        return "".join(blocks)

"""Reproduce the two offline studies using only public, equally weighted data."""

from collections import Counter
from pathlib import Path
from statistics import mean

from kryptolang import Kryptolang

from .language import KL3, verbs
from .metrics import distinguishable_pairs, mutual_information, relation_counts


DEMO_KEY = "kryptolang-demo"
_INVENTORY = Path(__file__).resolve().parents[1] / "data" / "vocabulary_en_v1.txt"


def packet_size(text: str) -> int:
    """Model the existing KL2 envelope. No key or encryption is needed for length."""
    raw_bytes = 12 + len(text.encode("utf-8")) + 16
    return len("kl2.") + (4 * raw_bytes + 2) // 3  # Unpadded Base64.


def _sizes(words, sizes):
    distinct, pairs = distinguishable_pairs(map(len, words), sizes)
    return {
        "mean_size": mean(sizes),
        "distinct_pairs": distinct,
        "equal_length_pairs": pairs,
    }


def _relation(labels, cues):
    tp, fp, fn = relation_counts(labels, cues)
    return {"tp": tp, "fp": fp, "fn": fn}


def _role_sizes(words, roles, bodies):
    """Measure packet length for one ASCII spelling per equally weighted row."""
    sizes = list(map(packet_size, bodies))
    result = _sizes(words, sizes)
    result["role_size_bits"] = mutual_information(roles, sizes)
    lengths = list(map(len, words))  # V1 contains ASCII only.
    result["role_size_given_length_bits"] = (
        mutual_information(roles, zip(lengths, sizes)) - mutual_information(roles, lengths)
    )
    return result


def _score(rows, mode):
    words = [r["word"] for r in rows]
    roles = [r["role"] for r in rows]
    bodies = [r[mode] for r in rows]
    result = _role_sizes(words, roles, bodies)
    if mode == "word":
        return result  # Direct encrypted UTF-8 has no bare artificial language.
    if mode == "kl2":
        prefixes = [s[:6] for s in bodies]  # Two three-letter syllables.
        markers = [s[-3:] for s in bodies]
    else:
        prefixes = [s[:4] for s in bodies]  # Two two-letter syllables.
        markers = [s[4:] for s in bodies]  # Includes the empty base marker.
    result["family"] = _relation((r["lemma"] for r in rows), prefixes)
    result["role"] = _relation(roles, markers)
    for kind in ("regular", "irregular"):
        # Base-past pairs are an especially useful check on a spelling-only codec.
        forms = {(r["lemma"], r["role"]): p for r, p in zip(rows, prefixes) if r["kind"] == kind}
        result[kind + "_past_matches"] = sum(
            p == forms[lemma, "past"] for (lemma, role), p in forms.items() if role == "base"
        )
    return result


def _membership(words, known, bodies):
    sizes = list(map(packet_size, bodies))
    stats = _sizes(words, sizes)
    inside = {size for size, flag in zip(sizes, known, strict=True) if flag}
    outside = {size for size, flag in zip(sizes, known, strict=True) if not flag}
    stats["membership_bits"] = mutual_information(known, sizes)
    stats["membership_separated"] = inside.isdisjoint(outside)
    return stats


def _pad(body, step):
    """Pad an ASCII translation before sealing. Bare bodies never contain NUL."""
    return body + "\0" * (-len(body) % step)


def _sentences(fixed):
    """Matched counterexamples, selected to illustrate padding boundaries."""
    results = []
    for template in ("We {}.", "We {} together.", "They {} every Sunday."):
        for word in ("walk", "hike"):
            message = template.format(word)
            body = fixed.translate(message)
            if fixed.translate_back(body) != message:
                raise ValueError(f"Sentence round trip failed for {message!r}.")
            results.append({
                "message": message,
                "body_bytes": len(body),
                "packet_chars": packet_size(body),
                "padded_chars": {str(n): packet_size(_pad(body, n)) for n in (16, 32, 64)},
            })
    return results


def _inventory():
    words = _INVENTORY.read_text(encoding="ascii").splitlines()
    if len(words) != 10_000 or len(set(words)) != len(words) or not all(
        word.isalpha() and word.islower() for word in words
    ):
        raise ValueError("The spelling control requires the 10,000 lowercase ASCII entries.")
    return words


def _control(kl2, fixed):
    """Repeat the spelling control, then test membership in a mixed vocabulary."""
    words = _inventory()
    vocab = set(words)
    pairs = [(w, w + s) for w in words if len(w) >= 2 for s in ("ed", "ing") if w + s in vocab]
    # Encoding letters separately disables suffix contraction without touching KL2.
    alphabet = {c: kl2.translate(c) for c in set("".join(words))}
    variants = {
        "word": words,
        "kl2": [kl2.translate(w) for w in words],
        "letters": ["".join(alphabet[c] for c in w) for w in words],
        "fixed": [fixed.translate(w) for w in words],
    }
    known_words = {word for v in verbs() for _, word in v.forms()}
    known = [w in known_words for w in words]
    result = {"words": len(words), "known": sum(known), "literal_pairs": len(pairs)}
    for mode, bodies in variants.items():
        stats = _membership(words, known, bodies)
        if mode in ("kl2", "letters"):
            table = dict(zip(words, bodies))
            stats["prefix_matches"] = sum(table[b].startswith(table[a]) for a, b in pairs)
        result[mode] = stats
    result["padding"] = {}
    for step in (8, 16, 32, 64):
        padded = (_pad(s, step) for s in variants["fixed"])
        result["padding"][str(step)] = _membership(words, known, padded)
    return result


def run():
    """Return all 400 observations and aggregate counts, without random ciphertexts."""
    codecs = {
        "kl2": Kryptolang(DEMO_KEY),
        "short": KL3(DEMO_KEY, mark_base=False),
        "fixed": KL3(DEMO_KEY),
    }
    rows = []
    for v in verbs():
        for role, word in v.forms():
            row = dict(lemma=v.base, kind=v.kind, role=role, word=word)
            for name, codec in codecs.items():
                body = codec.translate(word)
                if codec.translate_back(body) != word:
                    raise ValueError(f"{name} round trip failed for {word!r}.")
                row[name] = body
            rows.append(row)
    return {
        "demo_key": DEMO_KEY,
        "kinds": dict(Counter(v.kind for v in verbs())),
        "modes": {mode: _score(rows, mode) for mode in ("word", *codecs)},
        "control": _control(codecs["kl2"], codecs["fixed"]),
        "sentences": _sentences(codecs["fixed"]),
        "rows": rows,
    }

"""Reproduce the short-word experiment with the same keys and samples per mode."""

from collections import Counter
from pathlib import Path
import re
from statistics import mean, median

from .experiment import DEMO_KEY, _inventory, _membership, _relation, _role_sizes
from .generalization import unseen
from .language import verbs
from .morphology import analyse
from .productive import ProductiveKL3
from .syllabic import minimum_length


_STORY = Path(__file__).resolve().parents[1] / "kl2-1000-words" / "original.txt"
_MODES = {"compact": {}, "syllabic": {"syllabic": True}, "siv": {"siv": True}}
_KEYS = (DEMO_KEY,) + tuple(f"kl3-length-study-{i}" for i in range(1, 8))


def _lengths(sizes):
    return {
        "mean": mean(sizes), "median": median(sizes), "min": min(sizes), "max": max(sizes),
        "in_range": sum(6 <= n <= 10 for n in sizes), "count": len(sizes),
    }


def _edge_matches(lemmas, roots, index):
    """Compare only distinct lemmas of the same original length."""
    truth = [(len(w), w[index]) for w in lemmas]
    cues = [(len(w), r[:2] if index == 0 else r[-2:]) for w, r in zip(lemmas, roots, strict=True)]
    return _relation(truth, cues)


def _orthography(lemmas, mode, codec):
    # Compare one explicit base per lemma. Otherwise an incorrect analysis of
    # the input would contaminate the spelling measurement.
    by_key = {}
    offset = 2 if mode == "siv" else 0
    for key in _KEYS:
        current = codec if key == DEMO_KEY else ProductiveKL3(key, **_MODES[mode])
        roots = [current.encode_form(w, "base")[offset:-current.marker_size] for w in lemmas]
        by_key[key] = {"first": _edge_matches(lemmas, roots, 0), "last": _edge_matches(lemmas, roots, -1)}
    pairs = sum(n * (n - 1) // 2 for n in Counter(map(len, lemmas)).values())
    rates = {}
    for edge in ("first", "last"):
        counts = [result[edge] for result in by_key.values()]
        same = counts[0]["tp"] + counts[0]["fn"]
        rates[edge] = {
            "same": mean(c["tp"] / same for c in counts),
            "different": mean(c["fp"] / (pairs - same) for c in counts),
        }
    return {"pairs_per_key": pairs, "rates": rates, "by_key": by_key}


def run_lengths():
    """Measure bare word lengths separately from modeled packet lengths."""
    sample = unseen()
    lemmas = [v.base for v in verbs() + sample]
    roles = [role for v in sample for role, _ in v.forms()]
    source = _STORY.read_text(encoding="utf-8")
    samples = {
        "unseen": [w for v in sample for _, w in v.forms()],
        "inventory": _inventory(),
        "story": re.findall("[a-zA-Z]+", source),
    }
    original = {w for v in verbs() for _, w in v.forms()}
    known = [w in original for w in samples["inventory"]]
    # The ungrouped control needs only lengths, not a second wire format.
    minimum = {name: [minimum_length(analyse(w.lower()).lemma) for w in words]
               for name, words in samples.items()}
    results = {name: {"english": _lengths(list(map(len, words))), "minimum": _lengths(minimum[name])}
               for name, words in samples.items()}
    modes = {}
    for mode, options in _MODES.items():
        codec = ProductiveKL3(DEMO_KEY, **options)
        if codec.translate_back(codec.translate(source)) != source:
            raise ValueError(f"{mode} did not recover the complete story.")
        cases = {}
        for name, words in samples.items():
            bodies = [codec.translate(w) for w in words]
            if any(codec.translate_back(body) != w for w, body in zip(words, bodies, strict=True)):
                raise ValueError(f"{mode} round trip failed for {name}.")
            results[name][mode] = _lengths(list(map(len, bodies)))
            cases[name] = bodies
        bodies = cases["unseen"]
        cut = codec.marker_size
        modes[mode] = {
            "family": _relation((v.base for v in sample for _ in v.forms()), (s[:-cut] for s in bodies)),
            "role": _relation(roles, (s[-cut:] for s in bodies)),
            "orthography": _orthography(lemmas, mode, codec),
            "role_sizes": _role_sizes(samples["unseen"], roles, bodies),
            "membership": _membership(samples["inventory"], known, cases["inventory"]),
        }
    control = {
        "role_sizes": _role_sizes(samples["unseen"], roles, ("x" * n for n in minimum["unseen"])),
        "membership": _membership(samples["inventory"], known, ("x" * n for n in minimum["inventory"])),
    }
    return {"demo_key": DEMO_KEY, "lengths": results, "modes": modes, "minimum": control}

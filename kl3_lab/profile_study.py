"""Reproduce the KL3 profile-recognition experiment using only public data."""

from collections import Counter
import hashlib
from math import log2
import re
from statistics import mean

from .experiment import DEMO_KEY, _inventory, _pad, _relation, _role_sizes, _sizes, packet_size
from .generalization import unseen
from .language import verbs
from .lengths import _STORY, _lengths
from .metrics import mutual_information
from .phonetics import PROFILES, split_syllables
from .productive import ProductiveKL3


_STEPS = (1, 2, 4, 8, 16)
_KEYS_PER_PROFILE = 16


def compatible(form, stress=None):
    """Public observer. Only letters, clusters and optionally stress are available."""
    parts = split_syllables(form)
    return frozenset(name for name, p in PROFILES.items()
                     if p.accepts(parts) and (stress is None or p.stress_index(parts) == stress))


def _batches():
    # Ten disjoint batches of 17. Keep the same prefixes for every key.
    words = [v.base for v in verbs() + unseen()]
    words.sort(key=lambda word: hashlib.sha256(word.encode("ascii")).digest())
    return [words[i:i+17] for i in range(0, len(words), 17)]


def _keys(count):
    """Stratify by the actual automatic choice, without looking at outcomes."""
    used = Counter()
    i = 0
    while used.total() < count * len(PROFILES):
        phrase = f"kl3-profile-study-v1-{i:04d}"
        i += 1
        codec = ProductiveKL3(phrase, phonetic="auto")
        name = codec.profile.id
        if used[name] < count:
            used[name] += 1
            yield phrase, codec


def _statistics(trials):
    labels, sets = zip(*trials)
    counts = Counter(map(len, sets))
    return {
        "trials": len(trials),
        "unique": counts[1],
        "remaining": {str(n): counts[n] for n in range(1, 5)},
        "uniform_guess_success": mean(1 / len(candidates) for candidates in sets),
        "profile_bits": mutual_information(labels, sets),
        # H(P|observation) <= E[log2 |compatible profiles|] for this sample.
        "lower_bound_bits": 2 - mean(log2(len(candidates)) for candidates in sets),
    }


def recognition(keys_per_profile=_KEYS_PER_PROFILE):
    """Intersect public profiles for separate words under one unknown key."""
    if not isinstance(keys_per_profile, int) or keys_per_profile < 1:
        raise ValueError("A positive number of keys per profile is required.")
    batches = _batches()
    trials = {channel: {n: [] for n in _STEPS} for channel in ("spelling", "stress")}
    keys = {}
    for phrase, codec in _keys(keys_per_profile):
        actual = codec.profile.id
        keys[phrase] = actual
        for batch in batches:
            remaining = {name: frozenset(PROFILES) for name in trials}
            for n, lemma in enumerate(batch[:max(_STEPS)], 1):
                form = codec.encode_form(lemma, "base")
                stress = codec.profile.read(form).stress
                remaining["spelling"] &= compatible(form)
                remaining["stress"] &= compatible(form, stress)
                for channel, options in remaining.items():
                    if actual not in options:
                        raise ValueError("Observer eliminated the actual profile.")
                    if n in _STEPS:
                        trials[channel][n].append((actual, options))
    return {
        "keys": keys, "batches": batches,
        "channels": {channel: {str(n): _statistics(rows) for n, rows in runs.items()}
                     for channel, runs in trials.items()},
    }


def _compare(name, samples, story, roles, families):
    codec = ProductiveKL3(DEMO_KEY, phonetic=name)
    profile = codec.profile
    entire = codec.translate(story)
    if codec.translate_back(entire) != story:
        raise ValueError("Story mismatch.")
    lengths, bodies = {}, {}
    for label, words in samples.items():
        forms = bodies[label] = [codec.translate(w) for w in words]
        lengths[label] = _lengths(list(map(len, forms)))
        for word, form in zip(words, forms, strict=True):
            reading = profile.read(form)
            if "".join(reading.syllables) != form.lower() or codec.translate_back(form) != word:
                raise ValueError(f"{name} failed for {word!r}.")
    evaluated = bodies["unseen"]
    return {
        "clusters": len(profile.clusters),
        "lengths": lengths,
        "distinct_inventory_ipa": len({profile.read(s).ipa for s in bodies["inventory"]}),
        "family": _relation(families, (s[:-1] for s in evaluated)),
        "role": _relation(roles, (s[-1] for s in evaluated)),
        "packet": _role_sizes(samples["unseen"], roles, evaluated),
        "padding": {str(n): _role_sizes(samples["unseen"], roles, [_pad(s, n) for s in evaluated])
                    for n in (8, 10, 16)},
        "inventory_padding": {
            str(n): _sizes(samples["inventory"], [packet_size(_pad(s, n)) for s in bodies["inventory"]])
            for n in (1, 8, 10, 16, 20)
        },
    }


def run_profiles():
    sample = unseen()
    roles = [role for v in sample for role, _ in v.forms()]
    families = [v.base for v in sample for _ in v.forms()]
    story = _STORY.read_text(encoding="utf-8")
    samples = {
        "unseen": [w for v in sample for _, w in v.forms()],
        "inventory": _inventory(),
        "story": re.findall("[a-zA-Z]+", story),
    }
    return {
        "demo_key": DEMO_KEY,
        "english": {label: _lengths(list(map(len, words))) for label, words in samples.items()},
        "profiles": {name: _compare(name, samples, story, roles, families) for name in PROFILES},
        "recognition": recognition(),
    }

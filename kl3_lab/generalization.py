"""Out-of-vocabulary study. Only the evaluator reads the unseen labels."""

from collections import Counter
import csv
from pathlib import Path

from .experiment import DEMO_KEY, _inventory, _membership, _relation, _role_sizes
from .language import KL3, Verb, verbs
from .morphology import analyse, paradigm
from .productive import ProductiveKL3


_UNSEEN = Path(__file__).resolve().parents[1] / "data" / "kl3_unseen_v1.tsv"


def unseen():
    with _UNSEEN.open(encoding="ascii", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t")
        if next(rows, []) != list(Verb._fields):
            raise ValueError("Unexpected evaluation header.")
        sample = tuple(Verb(*row) for row in rows)
    if Counter(v.kind for v in sample) != {"regular": 50, "invented": 10, "irregular": 10}:
        raise ValueError("Unexpected evaluation groups.")
    forms = {w for v in sample for _, w in v.forms()}
    if len(forms) != 280 or not all(w.isalpha() and w.islower() for w in forms):
        raise ValueError("Expected 280 distinct lowercase English spellings.")
    if any(w in forms for v in verbs() for _, w in v.forms()):
        raise ValueError("Evaluation and original vocabulary overlap.")
    return sample


def _observe(sample, codecs):
    rows = []
    for v in sample:
        generated = paradigm(v.base)
        for role, word in v.forms():
            predicted = getattr(generated, role)
            # The automatic path sees a single test spelling without its label.
            guess = analyse(word)
            row = dict(kind=v.kind, lemma=v.base, role=role, word=word, generated=predicted,
                       guessed_lemma=guess.lemma, guessed_role=guess.role)
            for name, codec in codecs.items():
                body = codec.translate(word)
                if codec.translate_back(body) != word:
                    raise ValueError(f"{name} failed to recover {word!r}.")
                if codec.translate_back(codec.encode_form(v.base, role)) != predicted:
                    raise ValueError(f"{name} failed to recover the generated {role} of {v.base!r}.")
                row[name] = body
            rows.append(row)
    return rows


def _group(rows):
    derived = [r for r in rows if r["role"] != "base"]
    return {
        "generated": sum(r["word"] == r["generated"] for r in derived),
        "derived": len(derived),
        "past": sum(r["word"] == r["generated"] for r in derived if r["role"] == "past"),
        "lemmas": len(rows) // 4,
        "analysed": sum((r["lemma"], r["role"]) == (r["guessed_lemma"], r["guessed_role"]) for r in rows),
        "forms": len(rows),
    }


def _initials(lemmas, codec, offset):
    # Compare only distinct lemmas of equal length, one explicit base per lemma.
    # In SIV mode skip the two constant format letters before the first syllable.
    first = [codec.encode_form(w, "base")[offset:offset+2] for w in lemmas]
    return _relation(((len(w), w[0]) for w in lemmas), zip(map(len, lemmas), first))


def _pad_compact(form):
    # Match the SIV experiment's eight-letter lemma buckets before outer sealing.
    # Compact roots cost two bytes per letter, plus a two-byte grammatical marker.
    return form + "\0" * ((2 - len(form)) % 16)


def run_productive():
    """Compare two root spellings with the same markers, grammar and guesses."""
    sample = unseen()
    codecs = {"compact": ProductiveKL3(DEMO_KEY), "siv": ProductiveKL3(DEMO_KEY, siv=True)}
    rows = _observe(sample, codecs)
    groups = {name: _group([r for r in rows if r["kind"] == name])
              for name in ("regular", "invented", "irregular")}

    lemmas = [v.base for v in verbs() + sample]
    roles = [r["role"] for r in rows]
    words = [r["word"] for r in rows]
    modes = {}
    for mode in ("word", "compact", "padded", "siv"):
        if mode == "padded":
            bodies = [_pad_compact(r["compact"]) for r in rows]
        else:
            bodies = [r[mode] for r in rows]
        stats = _role_sizes(words, roles, bodies)
        if mode in codecs:
            stats["family"] = _relation((r["lemma"] for r in rows), (s[:-2] for s in bodies))
            stats["role"] = _relation(roles, (s[-2:] for s in bodies))
            stats["initial"] = _initials(lemmas, codecs[mode], 2 if mode == "siv" else 0)
        modes[mode] = stats

    inventory = _inventory()
    original = {w for v in verbs() for _, w in v.forms()}
    known = [w in original for w in inventory]
    fixed = KL3(DEMO_KEY)
    compact = list(map(codecs["compact"].translate, inventory))
    membership = {
        "fixed": _membership(inventory, known, map(fixed.translate, inventory)),
        "compact": _membership(inventory, known, compact),
        "padded": _membership(inventory, known, map(_pad_compact, compact)),
        "siv": _membership(inventory, known, map(codecs["siv"].translate, inventory)),
    }
    return {"demo_key": DEMO_KEY, "groups": groups, "modes": modes, "rows": rows,
            "membership": membership, "inventory_size": len(inventory), "known": sum(known)}

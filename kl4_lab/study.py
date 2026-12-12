"""Reproduce the KL4 measurements. All keys and English prompts are public."""

from collections import Counter
from dataclasses import asdict
import re

from kl3_lab.experiment import DEMO_KEY, _inventory
from kl3_lab.generalization import unseen
from kl3_lab.lengths import _STORY, _lengths
from kl3_lab.metrics import mutual_information

from .codec import KL4
from .english import parse_clause, surface
from .evaluation import _DATA, _NEW, evaluate
from .grammar import FORMS, MODELS
from .lessons import read_lessons


_LEMMAS = "walk help play teach make write sing drink go take see paint".split()


def _signature(column):
    """Public equality pattern, independent of the actual spellings."""
    seen = {}
    return tuple(seen.setdefault(x, len(seen)) for x in column)


def _patterns(rows):
    return Counter(_signature(column) for column in zip(*rows, strict=True)
                   if len(set(column)) > 1)


def _compatible(row, choice):
    """Test a lesson choice using the printed examples, never the answer or key."""
    pairs = row["examples"]
    if row["task"] == "sentence":
        source = [ex["english"].split() for ex in pairs] + [choice.split()]
        target = [ex["kl4"].split() for ex in pairs] + [row["prompt"].split()]
        # Ignore constant cues and agreement. Each remaining word must have a
        # corresponding English column with exactly the same equality pattern.
        return _patterns(source) == _patterns(target)
    words = [ex["kl4"] for ex in pairs] + [choice]
    if row["model"] == "fusional":
        # In this hypothesis class any injective assignment of joint markers fits.
        return len({w[:-2] for w in words}) == 1 and len({w[-2:] for w in words}) == 4
    labels = [ex["english"] for ex in pairs] + [row["prompt"]]
    features = []
    for label in labels:
        analysis = parse_clause(label.split())
        if analysis is None:
            raise ValueError(f"Unknown reference form: {label}")
        features.append((analysis.tense, analysis.number))
    markers = ([w.split() for w in words] if row["model"] == "analytic" else
               [(w[:-3], w[-3], w[-2:]) for w in words])
    return _patterns(features) == _patterns(markers)


def lesson_constraints():
    result = {}
    for row in read_lessons()["rounds"]:
        valid = [i for i, choice in enumerate(row["choices"]) if _compatible(row, choice)]
        if row["answer"] not in valid:
            raise ValueError(f"Inconsistent exercise {row['id']}.")
        name = row["model"] + "/" + row["task"]
        result.setdefault(name, []).append(len(valid))
    return result


def _keys(count):
    """Stratify by automatic grammar alone, before measuring any outputs."""
    seen = Counter()
    n = 0
    while seen.total() < count * len(MODELS):
        phrase = f"kl4-study-v1-{n:03d}"
        n += 1
        codec = KL4(phrase)
        name = codec.grammar.model
        if seen[name] < count:
            seen[name] += 1
            yield phrase, codec


def _units(form):
    # Each vowel ends one group. Within the same lemma only the markers vary.
    return re.findall("[^aeiouy]*[aeiouy]", form.replace(" ", ""))


def _scores(rows):
    labels, predictions = zip(*rows)
    return {"trials": len(rows), "correct": sum(a == b for a, b in rows),
            "bits": mutual_information(labels, predictions)}


def guess_model(forms):
    """Public test for an unordered four-form paradigm of one regular verb."""
    if any(" " in form for form in forms):
        return "analytic"
    # A fused marker leaves an invariant prefix. A separate vowel varies.
    return "fusional" if len({word[:-2] for word in forms}) == 1 else "agglutinative"


def leakage(keys_per_model=12):
    """Two balanced alternatives. Observe a verb alone, then the clause cue."""
    if type(keys_per_model) is not int or keys_per_model < 1:
        raise ValueError("A positive integer number of keys per model is required.")
    rows = {name: {"verb": [], "direct_cue": [], "cue": []} for name in MODELS}
    identification = {"spelling": [], "joined_control": []}
    keys = {}
    for phrase, codec in _keys(keys_per_model):
        model = codec.grammar.model
        keys[phrase] = model
        forms = frozenset(codec.encode_verb("walk", t, n)
                          for t in ("present", "past") for n in ("sg", "pl"))
        identification["spelling"].append((model, guess_model(forms)))
        joined = frozenset(form.replace(" ", "") for form in forms)
        identification["joined_control"].append((model, guess_model(joined)))
        for lemma in _LEMMAS:
            past = surface(lemma, "past")
            source = [f"She {past}.", f"They {past}.", f"They {lemma}."]
            verbs, direct, cues = [], [], []
            for sentence, features in zip(source, (("past", "sg"), ("past", "pl"), ("present", "pl"))):
                body = codec.translate(sentence)
                trace, = codec.explain(sentence)
                verb = codec.encode_verb(lemma, *features)
                if verb not in trace.output or codec.translate_back(body) != sentence:
                    raise ValueError(f"Unexpected control translation: {sentence}")
                verbs.append(_units(verb))
                # Counterfactual control. Store the English form explicitly
                # instead of coding only deviations from the default reading.
                a = trace.analysis
                direct.append(codec.cues.encode(a.roles, FORMS.index(a.form), a.question, trace.dependent))
                cues.append(body.split()[0])
            # One change (number only) or two (number and tense).
            for i in (1, 2):
                differences = sum(a != b for a, b in zip(verbs[0], verbs[i], strict=True))
                rows[model]["verb"].append((i == 2, differences >= 2))
                rows[model]["direct_cue"].append((i == 2, direct[0] != direct[i]))
                rows[model]["cue"].append((i == 2, cues[0] != cues[i]))
    return {
        "lemmas": _LEMMAS, "keys": keys,
        "model_guess": {name: _scores(trials) for name, trials in identification.items()},
        "models": {model: {name: _scores(trials) for name, trials in channels.items()}
                   for model, channels in rows.items()},
    }


def _measure(codec, story, clauses, heldout):
    body = codec.translate(story)
    if codec.translate_back(body) != story:
        raise ValueError("Story failed to round-trip.")
    for sentence in clauses:
        if codec.translate_back(codec.translate(sentence)) != sentence:
            raise ValueError(f"Clause failed to round-trip: {sentence}")
    traces = codec.explain(story)
    cue_letters = sum(len(t.cue) for t in traces)
    # Only English letters count. The denominator is fixed even if the
    # language creates separate words for grammatical features.
    letter_count = len(re.findall("[A-Za-z]", body))
    count = len(re.findall("[A-Za-z]+", story))
    forms = []
    for lemma in heldout:
        for tense, number in (("present", "sg"), ("present", "pl"), ("past", "sg"), ("past", "pl")):
            verb = codec.encode_verb(lemma, tense, number)
            if codec.decode_verb(verb) != (lemma, tense, number, False):
                raise ValueError("Verb mismatch.")
            if not all(r.ipa for r in codec.pronounce(verb)):
                raise ValueError("Missing pronunciation.")
            forms.append(verb)
    return {
        "grammar": asdict(codec.grammar), "profile": codec.profile.id,
        "story": {"english_words": count, "english_letters": len(re.findall("[A-Za-z]", story)),
                  "clauses": len(traces), "cue_letters": cue_letters,
                  "letters_per_source_word": letter_count / count,
                  "without_cues": (letter_count - cue_letters) / count,
                  "characters_with_layout": len(body)},
        "manual_sentences_recovered": len(clauses),
        "verbs": _lengths([len(word.replace(" ", "")) for word in forms]),
        "verb_mean_tokens": sum(len(word.split()) for word in forms) / len(forms),
    }


def run_study(keys_per_model=12):
    story = _STORY.read_text(encoding="utf-8")
    clauses = [line.split("\t")[0] for path in (_DATA, _NEW)
               for line in path.read_text(encoding="utf-8").splitlines()[1:]]
    heldout = [v.base for v in unseen()]
    # For single words the lexical layer is shared across all three models.
    codec = KL4(DEMO_KEY)
    widths = []
    for word in _inventory():
        translated = codec.translate(word)
        if codec.translate_back(translated) != word:
            raise ValueError(f"Inventory mismatch: {word}")
        widths.append(len(translated))
    return {
        "version": 1, "demo_key": DEMO_KEY, "inventory": _lengths(widths),
        "english": {"development": evaluate(), "new": evaluate(_NEW)},
        "models": {m: _measure(KL4(DEMO_KEY, model=m), story, clauses, heldout) for m in MODELS},
        "leakage": leakage(keys_per_model),
        "compatible_choices": lesson_constraints(),
    }

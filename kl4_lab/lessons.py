"""Rebuild the offline self-test and validate participant-controlled JSON exports."""

from collections import defaultdict
import hashlib
from itertools import product
import json
from pathlib import Path
from statistics import median

from .codec import KL4
from .english import surface
from .grammar import MODELS


_PATH = Path(__file__).with_name("exercises.js")
_PREFIX = "window.KL4_LESSONS = "
_FORMS = (("present", "sg"), ("present", "pl"), ("past", "sg"), ("past", "pl"))
_SENTENCES = (
    (("She", "He"), ("likes", "sees"), ("cats", "dogs")),
    (("They", "We"), ("paint", "make"), ("boats", "cars")),
    (("Alice", "Ben"), ("reads", "writes"), ("books", "letters")),
)


def _order(label, choices):
    return sorted(choices, key=lambda x: hashlib.sha256((label + "/" + x).encode()).digest())


def _question(label, model, task, examples, prompt, options, correct):
    choices = _order(label, options)
    if len(set(choices)) != 4 or correct not in choices:
        raise ValueError("Expected four distinct alternatives including the correct answer.")
    return dict(id=label, model=model, task=task, examples=examples, prompt=prompt,
                choices=choices, answer=choices.index(correct))


def _form(codec, label, lemma, target):
    forms = []
    for tense, number in _FORMS:
        pronoun = "She" if number == "sg" else "They"
        kind = "past" if tense == "past" else "third" if number == "sg" else "base"
        gloss = pronoun + " " + surface(lemma, kind)
        forms.append(dict(english=gloss, kl4=codec.encode_verb(lemma, tense, number)))
    missing = forms.pop(target)
    correct = missing["kl4"]
    # All four options are unseen. The distractors have the same sound inventory,
    # number of particles and length as the target, but use other marker values.
    model = codec.grammar.model
    tokens = correct.split()
    if model == "analytic":
        positions = [i for i, t in enumerate(tokens) if len(t) == 2]
        units = [tokens[i] for i in positions]
        def candidate(a, b):
            trial = tokens[:]
            trial[positions[0]], trial[positions[1]] = a, b
            return " ".join(trial)
    else:
        units = [correct[-3], correct[-2:]]
        def candidate(a, b):
            return correct[:-3] + a + b

    pool = _order(label + "/markers", codec.cues.digits)
    all_forms = [correct] + [row["kl4"] for row in forms]
    used = ({s for w in all_forms for s in w.split() if len(s) == 2}
            if model == "analytic" else {w[-2:] for w in all_forms})
    fresh = [s for s in pool if s not in used]
    a, b = units
    if model == "fusional":
        options = [correct] + [candidate(a, x) for x in fresh[:3]]
    else:
        if model == "analytic":
            alt_a = fresh[1]
        else:
            used = {row["kl4"][-3] for row in forms}
            alt_a = next(x for x in _order(label, "aeiouy") if x not in used)
        options = [candidate(x, y) for x, y in product((a, alt_a), (b, fresh[0]))]
    if set(options) & {r["kl4"] for r in forms}:
        raise ValueError("The missing form is already visible.")
    return _question(label, model, "form", forms, missing["english"], options, correct)


def _sentence(codec, label, axes, target):
    # Split the 2 x 2 x 2 grid by parity. Every token appears twice in training
    # and twice in the choices. No complete sentence occurs in both groups.
    examples, choices = [], []
    for bits in product(range(2), repeat=3):
        english = " ".join(axis[i] for axis, i in zip(axes, bits)) + "."
        kl4 = codec.translate(english)
        if codec.translate_back(kl4) != english or not codec.explain(english):
            raise ValueError(f"Unrecognised lesson sentence: {english}")
        if sum(bits) % 2:
            choices.append(english)
        else:
            examples.append(dict(english=english, kl4=kl4))
    correct = choices[target]
    return _question(label, codec.grammar.model, "sentence", examples,
                     codec.translate(correct), choices, correct)


def exercises():
    rows = []
    for i, lemma in enumerate(("walk", "help", "play")):
        for j in range(3):
            model = MODELS[(i + j) % 3]
            for task in ("form", "sentence"):
                label = f"kl4-v1-{i}-{model}-{task}"
                codec = KL4(label, model=model)
                item = (_form(codec, label, lemma, (3-i-j) % 4) if task == "form" else
                        _sentence(codec, label, _SENTENCES[i], (i+j) % 4))
                rows.append(item)
    # Keep the correct button approximately balanced (4 or 5 times out of 18).
    # Each model/task combination uses three different positions.
    by_id = {row["id"]: row for row in rows}
    groups = sorted({(row["model"], row["task"]) for row in rows})
    for i, group in enumerate(groups):
        labels = [r["id"] for r in rows if (r["model"], r["task"]) == group]
        for j, label in enumerate(_order("kl4/positions", labels)):
            row = by_id[label]
            old, new = row["answer"], (i + j) % 4
            opts = row["choices"]
            opts[old], opts[new] = opts[new], opts[old]
            row["answer"] = new
    return {"version": 1, "rounds": rows}


def build():
    data = json.dumps(exercises(), ensure_ascii=False, indent=2)
    _PATH.write_text(_PREFIX + data + ";\n", encoding="utf-8", newline="\n")


def read_lessons():
    raw = _PATH.read_text(encoding="utf-8")
    return json.loads(raw.removeprefix(_PREFIX).removesuffix(";\n"))


def score_attempt(data):
    """Recalculate the score against the published rounds, without trusting totals."""
    exercises = read_lessons()
    rows = exercises["rounds"]
    if (not isinstance(data, dict) or data.get("version") != 1
            or data.get("lessonVersion") != exercises["version"]
            or not isinstance(data.get("responses"), list) or len(data["responses"]) != len(rows)):
        raise ValueError("Expected a complete KL4 v1 exercise export.")
    groups = defaultdict(list)
    for actual, expected in zip(data["responses"], rows, strict=True):
        if not isinstance(actual, dict) or actual.get("id") != expected["id"]:
            raise ValueError("Missing or out-of-order response.")
        choice, duration = actual.get("choice"), actual.get("durationMs")
        if type(choice) is not int or choice not in range(4) or type(duration) is not int or duration < 0:
            raise ValueError("Invalid choice or duration.")
        for group in ("overall", expected["model"], expected["task"],
                      expected["model"] + "/" + expected["task"]):
            groups[group].append((choice == expected["answer"], duration))
    return {name: {"correct": sum(x for x, _ in items), "total": len(items),
                   "median_ms": median(t for _, t in items)} for name, items in groups.items()}


def compare_attempt(data):
    """Keep the two different tasks and their respective chance levels visible."""
    groups = score_attempt(data)
    study = json.loads(_PATH.with_name("results.json").read_bytes())
    return {
        "overall": groups["overall"], "chance": {"human_choice": 0.25, "binary_observer": 0.5},
        "by_model": {
            model: {"form": groups[model + "/form"], "sentence": groups[model + "/sentence"],
                    "compatible_form_choices": study["compatible_choices"][model + "/form"],
                    "binary_observer": study["leakage"]["models"][model]["verb"]}
            for model in MODELS
        },
    }


if __name__ == "__main__":
    build()

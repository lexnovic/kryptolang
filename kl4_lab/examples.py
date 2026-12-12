"""Rebuild the local English-to-KL4 examples played by index.html."""

import argparse
import json
from pathlib import Path

from kl3_lab.experiment import DEMO_KEY

from .codec import KL4
from .grammar import MODELS


_HERE = Path(__file__).resolve().parent
EXAMPLES = (
    "She walked. They walked. They walk.",
    "She walks.",
    "They walked.",
    "She helps him.",
    "Does he not help her?",
    "Why didn't she help him?",
    "The cat sees the dog.",
    "She helps him because he reads novels.",
    "I saw a saw.",
    "They read every day.",
    "They read yesterday.",
    "She's teaching English.",
    "The teachers will have finished.",
    "She flarned and they sang.",
)


def examples():
    codecs = {m: KL4(DEMO_KEY, model=m) for m in MODELS}
    items = []
    for english in EXAMPLES:
        rows = {}
        for model, codec in codecs.items():
            body = codec.translate(english)
            restored = codec.translate_back(body)
            if restored != english:
                raise ValueError(f"Example failed for {model} and {english!r}")
            clauses = []
            for trace in codec.explain(english):
                a = trace.analysis
                clauses.append(dict(cue=trace.cue, source="".join(a.roles),
                                    target=trace.target_roles, lemma=a.lemma, tense=a.tense,
                                    number=a.number, verb=trace.output[trace.target_roles.index("V")]))
            rows[model] = dict(body=body, restored=restored, clauses=clauses)
        items.append(dict(english=english, models=rows))
    return {"version": 1, "items": items}


def build(audio=False):
    data = examples()
    content = json.dumps(data, ensure_ascii=False, indent=2)
    (_HERE / "examples.js").write_text("window.KL4_EXAMPLES = " + content + ";\n",
                                      encoding="utf-8", newline="\n")
    if audio:
        from kl3_lab.voice import render_wav
        for model, row in data["items"][0]["models"].items():
            codec = KL4(DEMO_KEY, model=model)
            (_HERE / f"{model}.wav").write_bytes(render_wav(codec.speech(row["body"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", action="store_true", help="Also replace the three WAV recordings.")
    build(parser.parse_args().audio)

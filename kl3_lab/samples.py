"""Rebuild the public, offline listening examples with the optional voice package."""

import json
from pathlib import Path

from .experiment import DEMO_KEY
from .morphology import paradigm
from .phonetics import PROFILES
from .productive import ProductiveKL3
from .voice import render_wav


_LABELS = {
    "initial": ("Начальный", "На первом слоге"),
    "penult": ("Предпоследний", "На предпоследнем слоге"),
    "final": ("Конечный", "На последнем слоге"),
    "heavy": ("Подвижный", "На последнем закрытом слоге, иначе на первом"),
}
_LEMMAS = ("flarn", "go", "sing", "play", "walk", "make", "write", "hike")


def build(directory):
    audio = directory / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    codecs = {key: ProductiveKL3(DEMO_KEY, phonetic=key) for key in PROFILES}
    profiles = []
    for key, p in PROFILES.items():
        name, stress = _LABELS[key]
        profiles.append(dict(id=key, name=name, stress=stress,
                             description=f"y звучит как /{p.y}/, r как /{p.r}/. Буквы {p.omitted} нет."))
    items = []
    for lemma in _LEMMAS:
        for role, english in paradigm(lemma).forms():
            variants = {}
            for name, codec in codecs.items():
                form = codec.encode_form(lemma, role)
                reading = codec.profile.read(form)
                path = audio / f"{name}-{lemma}-{role}.wav"
                path.write_bytes(render_wav([reading.ipa]))
                variants[name] = dict(form=form, ipa=reading.ipa, syllables=reading.syllables,
                                      stress=reading.stress, audio="audio/" + path.name)
            items.append(dict(lemma=lemma, role=role, english=english, variants=variants))
    data = json.dumps(dict(profiles=profiles, items=items), ensure_ascii=False, indent=2)
    (directory / "examples.js").write_text("window.KL3 = " + data + ";\n", encoding="utf-8")
    demo = [items[0]["variants"][name]["ipa"] for name in codecs]
    (directory / "flarn.wav").write_bytes(render_wav(demo))


if __name__ == "__main__":
    build(Path(__file__).resolve().parents[1] / "talk")

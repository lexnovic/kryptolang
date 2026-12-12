import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from kl4_lab import KL4


# These keys place analytic particles on opposite sides of the verb.
AUTO_KEY = "kl4-roundtrip-v15"
TEXT = "She\twalked  home and they read a book.\r\nWhy didn’t she call? They're singing!"


class RoundTripTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = {}
        for model in ("auto", "analytic", "agglutinative", "fusional"):
            key = AUTO_KEY if model == "auto" else "kl4-demo"
            cls.pairs[model] = KL4(key, model=model), KL4(key, model=model)

    def check_roundtrip(self, text):
        for model, (sender, receiver) in self.pairs.items():
            with self.subTest(model=model, text=text):
                body = sender.translate(text)
                self.assertEqual(receiver.translate_back(body), text)

    def test_single_capitals_use_initial_case_without_changing_acronyms(self):
        for model, (sender, receiver) in self.pairs.items():
            with self.subTest(model=model):
                for letter in "AIXZ":
                    lower = sender.translate(letter.lower())
                    self.assertEqual(sender.translate(letter), lower.capitalize())
                    self.assertEqual(receiver.translate_back(lower.capitalize()), letter)
                    self.assertEqual(receiver.translate_back(lower.upper()), letter)
                    self.assertEqual(receiver.translate_back(lower), letter.lower())
                self.assertTrue(sender.translate("NASA").isupper())
                self.assertTrue(sender.translate("Nasa").istitle())
                text = "I opened the door."
                body = sender.translate(text)
                self.assertIn(sender.translate("I"), body.split())
                self.assertEqual(receiver.translate_back(body), text)
        self.check_roundtrip("A dog saw me. I saw NASA. I'm here. I'M HERE.")

    def test_legacy_caps_require_an_exact_old_spelling(self):
        codec = KL4("kryptolang-demo")
        text = "I opened the door."
        old = "idu vodiri zovizeci QOZUQI wekosetida."
        new = "idu vodiri zovizeci Qozuqi wekosetida."
        self.assertEqual(codec.translate(text), new)
        self.assertEqual(codec.translate_back(old), text)
        self.assertEqual(codec.translate_back(new), text)
        with self.assertRaises(ValueError):
            codec.translate_back(old.replace("QOZUQI", "QoZuQi"))

    def test_syntax_is_used_between_independent_participants(self):
        for model, (sender, receiver) in self.pairs.items():
            with self.subTest(model=model):
                traces = sender.explain(TEXT)
                self.assertEqual([t.analysis.lemma for t in traces], ["walk", "read", "call", "sing"])
                self.assertEqual(sender.translate(TEXT), receiver.translate(TEXT))
        self.check_roundtrip(TEXT)

    def test_layout_punctuation_and_literals(self):
        for text in (
            "", "  \t\r\n\n ", "I\tWALKED.\r\nShe   didn't\tgo!  ",
            "‘O’Brien’ — dogs' toys, rock'n'roll, we'll, I'M, l’été, MiXeD.",
            "«Мы шли» 🐾\u00a0Cafe\u0301\tfoo_42\x00\ud800",
            "She reads " + "word " * 62 + "!\nThey read " + "word " * 63 + ".",
        ):
            self.check_roundtrip(text)

    def test_seeded_spacing_and_apostrophes(self):
        rng = random.Random(4809)
        for _ in range(24):
            words = rng.choice(("Why didn't she help him", "They're reading O'Brien's book",
                                "She won't sing because he's sleeping", "I'll go when you've finished"))
            text = "".join(w.replace("'", rng.choice(("'", "’"))) +
                           rng.choice((" ", "   ", "\t", " \t ", "\t\t")) for w in words.split())
            self.check_roundtrip(text.rstrip() + "?")

    def test_fresh_receiver_with_different_hash_seed(self):
        # -I would ignore PYTHONHASHSEED. Import the project from an empty directory.
        seed = "741" if os.environ.get("PYTHONHASHSEED") != "741" else "742"
        env = dict(os.environ, PYTHONHASHSEED=seed, PYTHONPATH=str(Path(__file__).resolve().parents[1]))
        program = (
            "import json, sys\n"
            "from kl4_lab import KL4\n"
            "reader = KL4(sys.argv[1])\n"
            "print(json.dumps(reader.translate_back(json.load(sys.stdin))))"
        )
        body = self.pairs["auto"][0].translate(TEXT)
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.check_output(
                [sys.executable, "-s", "-B", "-c", program, AUTO_KEY], cwd=tmp, env=env,
                input=json.dumps(body), text=True, encoding="ascii",
            )
        self.assertEqual(json.loads(result), TEXT)

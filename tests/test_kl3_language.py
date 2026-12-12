from collections import Counter
from pathlib import Path
import subprocess
import sys
import unittest

from kl3_lab import KL3, ROLES, verbs


KEY = "kryptolang-demo"


class KL3LanguageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.marked = KL3(KEY)
        cls.unmarked = KL3(KEY, mark_base=False)

    def test_balanced_corpus(self):
        self.assertEqual(ROLES, ("base", "past", "ing", "third"))
        self.assertEqual(Counter(v.kind for v in verbs()), {"regular": 50, "irregular": 50})
        forms = {word for v in verbs() for _, word in v.forms()}
        self.assertEqual(len(forms), 400)
        for word in forms:
            self.assertRegex(word, r"^[a-z]+$")

    def test_all_forms_share_roots_and_role_markers_and_round_trip(self):
        for mark, codec in ((True, self.marked), (False, self.unmarked)):
            roots, markers = set(), {}
            for verb in verbs():
                root = codec.translate(verb.base)[:4]
                roots.add(root)
                for role, word in verb.forms():
                    form = codec.translate(word)
                    self.assertEqual(len(form), 4 if role == "base" and not mark else 6)
                    self.assertEqual(form, root + markers.setdefault(role, form[4:]))
                    for case in (str.lower, str.capitalize, str.upper):
                        self.assertEqual(codec.translate(case(word)), case(form))
                        self.assertEqual(codec.translate_back(case(form)), case(word))
            self.assertEqual(len(roots), 100)
            self.assertEqual(len(set(markers.values())), 4)

    def test_demo_vector_and_block_order(self):
        phrase = "go went going goes"
        for codec, base in ((self.marked, "lerunu"), (self.unmarked, "leru")):
            self.assertEqual([codec.translate(w) for w in phrase.split()],
                             [base, "leruse", "leruka", "lerure"])
            self.assertEqual(codec.translate(phrase), f"leruka leruse {base} lerure")

    def test_mixed_text_preserves_every_character(self):
        for codec in (self.marked, self.unmarked):
            for text in ("", "  \t\r\n", "Go WENT gOes flarning.  Привет! 👩🏽‍💻\r\n",
                         "study\tstudied  studying studies play", "Cafe\u0301\x00\ud800",
                         "123_abc ..?!\n\n" + "z" * 2048):
                body = codec.translate(text)
                self.assertTrue(body.isascii())
                self.assertEqual(codec.translate_back(body), text)
            for token in ("fLaRn", "gO", "unknown", "Ж"):
                self.assertTrue(codec.translate(token).startswith("a"))

    def test_independent_receiver_and_key_change(self):
        message = "Go went going goes. I tried flarning!"
        program = (
            "import sys; sys.path.insert(0, '.'); from kl3_lab import KL3\n"
            "for mark in (True, False):\n"
            "    print(KL3('kryptolang-demo', mark_base=mark).translate_back(input()))"
        )
        bodies = [k.translate(message) for k in (self.marked, self.unmarked)]
        recovered = subprocess.check_output(
            [sys.executable, "-I", "-B", "-c", program], cwd=Path(__file__).resolve().parents[1],
            input="\n".join(bodies) + "\n", text=True, encoding="ascii",
        )
        self.assertEqual(recovered.splitlines(), [message, message])
        self.assertNotEqual(KL3("another key").translate(message), bodies[0])

    def test_rejects_noncanonical_spellings_and_boundaries(self):
        for codec in (self.marked, self.unmarked):
            # Spelling "go" byte by byte bypasses its dictionary form.
            alias = codec.translate("g") + codec.translate("o")[1:]
            split_punctuation = " ".join([codec.translate("!")] * 2)
            for bad in (alias, split_punctuation, "Ж", "a", "!", "lEruSe", " leruse", "leruse  leruse"):
                with self.subTest(body=bad), self.assertRaises(ValueError):
                    codec.translate_back(bad)


if __name__ == "__main__":
    unittest.main()

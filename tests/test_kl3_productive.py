import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from kl3_lab import ProductiveKL3, ROLES
from kl3_lab.morphology import Analysis


ROOT = Path(__file__).resolve().parents[1]
KEY = "kryptolang-demo"


class ProductiveLanguageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plain = ProductiveKL3(KEY)
        cls.sealed = ProductiveKL3(KEY, siv=True)
        cls.codecs = (cls.plain, cls.sealed)

    def test_shared_markers_and_reversible_roots(self):
        for codec in self.codecs:
            roots, markers = set(), {}
            for lemma, words in (
                ("go", ("go", "went", "going", "goes")),
                ("flarn", ("flarn", "flarned", "flarning", "flarns")),
                ("zop", ("zop", "zopped", "zopping", "zops")),
            ):
                root = codec.encode_form(lemma, "base")[:-2]
                roots.add(root)
                for role, word in zip(ROLES, words, strict=True):
                    form = codec.encode_form(lemma, role)
                    self.assertEqual(form, root + markers.setdefault(role, form[-2:]))
                    self.assertEqual(codec.decode_form(form), Analysis(lemma, role))
                    self.assertEqual(codec.translate(word), form)
                    self.assertEqual(codec.translate_back(form), word)
            self.assertEqual(len(roots), 3)
            self.assertEqual(len(set(markers.values())), 4)

    def test_explicit_analyses_survive_identical_surface_spellings(self):
        for codec in self.codecs:
            ax = codec.encode_form("ax", "third")
            axe = codec.encode_form("axe", "third")
            self.assertNotEqual(ax, axe)
            self.assertEqual(codec.translate("axes"), ax)
            for form, lemma in ((ax, "ax"), (axe, "axe")):
                self.assertEqual(codec.decode_form(form), Analysis(lemma, "third"))
                self.assertEqual(codec.translate_back(form), "axes")
                self.assertEqual(codec.translate_back(form.capitalize()), "Axes")

    def test_text_preserves_case_and_fallback_tokens(self):
        for codec in self.codecs:
            for text in ("", " \t \r\n", "I A a X x Went GOES FlArN flarnING",
                         "We flarned!  Привет, 👩🏽‍💻\r\nCafe\u0301\t123_abc 42.\x00\ud800",
                         "z" * 2048):
                body = codec.translate(text)
                self.assertTrue(body.isascii())
                self.assertEqual(codec.translate_back(body), text)
            for case in (str.lower, str.capitalize, str.upper):
                self.assertEqual(codec.translate(case("went")), case(codec.translate("went")))
            for token in ("wEnT", "2", ".", "ж", "🙂"):
                self.assertTrue(codec.translate(token).startswith("a"))

    def test_receiver_needs_only_runtime_modules_and_original_dictionary(self):
        message = "We flarned! They went. A Zop."
        bodies = [codec.translate(message) for codec in self.codecs]
        program = (
            "import json, sys\n"
            "sys.path.insert(0, '.')\n"
            "from kl3_lab import ProductiveKL3\n"
            "key, bodies = json.load(sys.stdin)\n"
            "for siv, body in zip((False, True), bodies):\n"
            "    print(ProductiveKL3(key, siv=siv).translate_back(body))\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            for relative in (
                "language_rules.py", "open_vocabulary.py", "spelling.py",
                "kl3_lab/__init__.py", "kl3_lab/language.py", "kl3_lab/morphology.py",
                "kl3_lab/productive.py", "data/kl3_verbs_v1.tsv",
            ):
                target = Path(directory) / relative
                target.parent.mkdir(exist_ok=True)
                shutil.copyfile(ROOT / relative, target)
            result = subprocess.check_output(
                [sys.executable, "-I", "-B", "-c", program], cwd=directory,
                input=json.dumps([KEY, bodies]), text=True, encoding="ascii",
            )
        self.assertEqual(result.splitlines(), [message, message])
        for siv, codec in zip((False, True), self.codecs):
            other = ProductiveKL3("independent language", siv=siv)
            self.assertNotEqual(other.translate("flarn")[:-2], codec.translate("flarn")[:-2])

    def test_rejects_noncanonical_spellings_and_boundaries(self):
        for codec in self.codecs:
            alias = "a" + codec._fallback.encode("went")
            form = codec.translate("flarn")
            for bad in (alias, form[:-2] + "zz", form[:-1], form[:2] + form[2:].upper(),
                        codec.translate("x").capitalize(), " " + form, form + " ",
                        " ".join([codec.translate("!")] * 2)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    codec.translate_back(bad)
            with self.assertRaises(ValueError):
                codec.encode_form("flarn", "unknown")
            with self.assertRaises(ValueError):
                codec.decode_form(form.upper())

    def test_siv_padding_buckets_and_invalid_padding(self):
        lengths = []
        for n in (1, 7, 8, 9, 16, 17):
            word = "z" * n
            form = self.sealed.encode_form(word, "base")
            self.assertEqual(self.sealed.decode_form(form).lemma, word)
            lengths.append(len(form))
        a, b, c, d, e, f = lengths
        self.assertTrue(a == b == c < d == e < f)
        marker = self.sealed.translate("flarn")[-2:]
        for padded in ("flarn", "flarn" + "\0" * 11):
            alias = "i" + self.sealed._sealed.encode(padded) + marker
            with self.assertRaises(ValueError):
                self.sealed.decode_form(alias)

    def test_siv_authenticates_the_root_only(self):
        base = self.sealed.translate("flarn")
        # Substitute a valid syllable in the sealed bytes, leaving the framing intact.
        replacement = "pa" if base[2:4] != "pa" else "pi"
        changed = base[:2] + replacement + base[4:]
        with self.assertRaises(ValueError):
            self.sealed.translate_back(changed)
        past_marker = self.sealed.translate("went")[-2:]
        self.assertEqual(self.sealed.translate_back(base[:-2] + past_marker), "flarned")


if __name__ == "__main__":
    unittest.main()

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from kl3_lab import ProductiveKL3, ROLES


ROOT = Path(__file__).resolve().parents[1]
KEY = "kryptolang-demo"


class SyllabicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.codec = ProductiveKL3(KEY, syllabic=True)

    def test_shared_roots_and_single_vowel_markers(self):
        roots, markers = set(), {}
        for lemma, words in (
            ("go", ("go", "went", "going", "goes")),
            ("flarn", ("flarn", "flarned", "flarning", "flarns")),
            ("zop", ("zop", "zopped", "zopping", "zops")),
        ):
            root = self.codec.encode_form(lemma, "base")[:-1]
            roots.add(root)
            for role, word in zip(ROLES, words, strict=True):
                form = self.codec.encode_form(lemma, role)
                self.assertEqual(form, root + markers.setdefault(role, form[-1]))
                self.assertEqual(self.codec.translate(word), form)
                self.assertEqual(self.codec.translate_back(form), word)
        self.assertEqual(len(roots), 3)
        self.assertEqual(len(set(markers.values())), 4)
        self.assertLessEqual(set(markers.values()), set("aeiou"))

    def test_rank_boundaries_and_long_novel_lemmas(self):
        # Exercise both ends of each length, including leading and trailing a's.
        for n in (*range(1, 25), 63, 64, 65, 2048):
            for lemma in ("a" * n, "z" * n, ("azim" * n)[:n]):
                with self.subTest(length=n, prefix=lemma[:4]):
                    form = self.codec.encode_form(lemma, "base")
                    self.assertGreaterEqual(len(form), 6)
                    self.assertRegex(form, r"^(?:[bcdfghjklmnpqrstvwxyz]{1,2}[aeiou])+$")
                    self.assertEqual(self.codec.decode_form(form), (lemma, "base"))

    def test_explicit_homographs_and_key_change(self):
        forms = [self.codec.encode_form(w, "third") for w in ("ax", "axe")]
        self.assertNotEqual(*forms)
        for lemma, form in zip(("ax", "axe"), forms, strict=True):
            self.assertEqual(self.codec.decode_form(form), (lemma, "third"))
            self.assertEqual(self.codec.translate_back(form), "axes")
        other = ProductiveKL3("other language", syllabic=True)
        self.assertNotEqual(self.codec.translate("flarn")[:-1], other.translate("flarn")[:-1])

    def test_case_fallback_and_token_order(self):
        for word in ("Flarn", "FLARN", "I"):
            case = str.upper if word.isupper() else str.capitalize
            self.assertEqual(self.codec.translate(word), case(self.codec.translate(word.lower())))
        for message in ("", " \t\r\n", "a A i I wEnT 42 x_2", "We went!  Я пел. 🐾\r\nCafe\u0301\x00\ud800"):
            body = self.codec.translate(message)
            self.assertTrue(body.isascii())
            self.assertEqual(self.codec.translate_back(body), message)

    def test_fresh_receiver_without_evaluation_or_inventory_files(self):
        message = "We flarned. They went zorpulating!"
        body = self.codec.translate(message)
        with tempfile.TemporaryDirectory() as tmp:
            for relative in ("language_rules.py", "open_vocabulary.py", "spelling.py", "data/kl3_verbs_v1.tsv"):
                target = Path(tmp) / relative
                target.parent.mkdir(exist_ok=True)
                shutil.copyfile(ROOT / relative, target)
            shutil.copytree(ROOT / "kl3_lab", Path(tmp) / "kl3_lab", ignore=shutil.ignore_patterns("__pycache__"))
            program = (
                "import sys; sys.path.insert(0, '.')\n"
                "from kl3_lab import ProductiveKL3\n"
                "print(ProductiveKL3(sys.argv[1], syllabic=True).translate_back(input()))"
            )
            result = subprocess.check_output(
                [sys.executable, "-I", "-B", "-c", program, KEY], cwd=tmp,
                input=body + "\n", text=True, encoding="ascii",
            )
        self.assertEqual(result.rstrip("\r\n"), message)

    def test_rejects_malformed_roots_and_role_markers(self):
        with self.assertRaises(ValueError):
            ProductiveKL3(KEY, syllabic=True, siv=True)
        root = self.codec.translate("flarn")[:-1]
        used = {self.codec.encode_form("flarn", role)[-1] for role in ROLES}
        marker = self.codec.translate("go")[-1]
        unused = (set("aeiou") - used).pop()
        for form in (root, root + unused, "bab" + marker, "ibabab" + marker,
                     "baabab" + marker, "babbba" + root + marker, root + "e" + marker):
            with self.subTest(form=form):
                with self.assertRaises(ValueError):
                    self.codec.decode_form(form)
                with self.assertRaises(ValueError):
                    self.codec.translate_back(form)


if __name__ == "__main__":
    unittest.main()

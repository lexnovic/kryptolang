import json
from pathlib import Path
import subprocess
import sys
import unittest

from kl3_lab import verbs
from kl3_lab.generalization import run_productive


ROOT = Path(__file__).resolve().parents[1]


def cli(*args):
    return subprocess.check_output(
        [sys.executable, "-B", "-m", "kl3_lab", *args], cwd=ROOT, encoding="utf-8"
    )


class GeneralizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = run_productive()

    def test_test_set_is_disjoint_and_generation_excludes_the_base(self):
        old = {word for v in verbs() for _, word in v.forms()}
        new = {r["word"] for r in self.study["rows"]}
        self.assertEqual(len(new), 280)
        self.assertTrue(old.isdisjoint(new))
        groups = self.study["groups"]
        self.assertEqual(sum(r["derived"] for r in groups.values()), 210)
        self.assertEqual(groups["invented"]["generated"], 30)
        self.assertEqual(groups["regular"]["generated"], 150)
        self.assertEqual(groups["irregular"]["past"], 0)
        self.assertEqual(sum(r["analysed"] for r in groups.values()), 251)
        self.assertTrue(any(r["word"] == r["generated"] and r["lemma"] != r["guessed_lemma"]
                            for r in self.study["rows"]))

    def test_root_equality_preserved_but_letter_cue_changes(self):
        compact, siv = (self.study["modes"][name] for name in ("compact", "siv"))
        for field in ("family", "role"):
            self.assertEqual(compact[field], siv[field])
        self.assertEqual(compact["family"], {"tp": 356, "fp": 0, "fn": 64})
        self.assertEqual(compact["initial"], {"tp": 259, "fp": 0, "fn": 0})
        self.assertGreater(siv["initial"]["fn"], 0)
        self.assertGreater(siv["initial"]["fp"], 0)

    def test_size_control_and_membership(self):
        modes = self.study["modes"]
        self.assertGreater(modes["compact"]["role_size_given_length_bits"], 0.8)
        self.assertLess(modes["compact"]["role_size_bits"], 0.02)
        control = self.study["membership"]
        self.assertTrue(control["fixed"]["membership_separated"])
        self.assertFalse(control["compact"]["membership_separated"])
        for mode, size in (("padded", 66), ("siv", 151)):
            self.assertEqual(modes[mode]["mean_size"], size)
            self.assertEqual(modes[mode]["role_size_bits"], 0)
            self.assertGreater(control[mode]["membership_bits"], 0)
        for field in ("membership_bits", "distinct_pairs"):
            self.assertEqual(control["padded"][field], control["siv"][field])

    def test_cli_examples_and_reproducibility(self):
        self.assertEqual(json.loads(cli("--productive", "--json")), self.study)
        self.assertIn("setuterimise", cli("--lemma", "flarn"))
        self.assertIn("ax + third", cli("--lemma", "axe", "--siv"))
        message = "We flarned.  Привет!"
        self.assertIn(repr(message), cli("--productive", "--text", message))


if __name__ == "__main__":
    unittest.main()

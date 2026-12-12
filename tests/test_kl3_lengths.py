import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


def cli(*args):
    return subprocess.check_output(
        [sys.executable, "-B", "-m", "kl3_lab", "--syllabic", *args], cwd=ROOT, encoding="utf-8"
    )


class LengthStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = json.loads(cli("--json"))

    def test_includes_marker_and_counts_story_repetitions(self):
        for sample, count, in_range in (("story", 1000, 958), ("unseen", 280, 280),
                                        ("inventory", 10000, 7296)):
            lengths = self.study["lengths"][sample]
            actual = lengths["syllabic"]
            self.assertEqual((actual["count"], actual["in_range"]), (count, in_range))
            self.assertGreaterEqual(actual["min"], 6)
            self.assertLessEqual(actual["mean"], 10)
            self.assertLess(actual["mean"], lengths["compact"]["mean"])
            self.assertLess(actual["mean"], lengths["siv"]["mean"])
        self.assertEqual(self.study["lengths"]["inventory"]["syllabic"]["max"], 19)

    def test_morphology_and_length_tradeoff(self):
        modes = self.study["modes"]
        short = modes["syllabic"]
        for relation in ("family", "role"):
            for other in ("compact", "siv"):
                self.assertEqual(short[relation], modes[other][relation])
        self.assertEqual(short["family"], {"tp": 356, "fp": 0, "fn": 64})
        control = self.study["minimum"]["role_sizes"]
        actual = short["role_sizes"]
        self.assertEqual(actual["distinct_pairs"], 2489)
        self.assertLess(actual["distinct_pairs"], control["distinct_pairs"])
        self.assertLess(actual["role_size_given_length_bits"], control["role_size_given_length_bits"])

    def test_edge_match_rates(self):
        modes = self.study["modes"]
        study = modes["syllabic"]["orthography"]
        self.assertEqual(len(study["by_key"]), 8)
        self.assertEqual(study["pairs_per_key"], 4093)
        for edge in ("first", "last"):
            old = modes["compact"]["orthography"]["rates"][edge]
            self.assertEqual(old, {"same": 1.0, "different": 0.0})
            rates = study["rates"][edge]
            self.assertLess(abs(rates["same"] - rates["different"]), 0.01)

    def test_demo_examples(self):
        table = cli("--lemma", "flarn")
        for form in ("zelehuce", "zelehuco", "zelehucu", "zelehuca"):
            self.assertIn(form, table)
        text = "We flarned!  Привет."
        self.assertIn(repr(text), cli("--text", text))

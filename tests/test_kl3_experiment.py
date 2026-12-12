import json
from math import log2
from pathlib import Path
import subprocess
import sys
import unittest

from kryptolang import Kryptolang
from kl3_lab.experiment import DEMO_KEY, packet_size, run


ROOT = Path(__file__).resolve().parents[1]


class ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = run()

    def test_size_model_matches_real_kl2_packets(self):
        k = Kryptolang(DEMO_KEY)
        for word in ["", "hi", "typing", "online", "Привет!"] + [r["word"] for r in self.results["rows"]]:
            self.assertEqual(len(k.encrypt(word)), packet_size(k.translate(word)))

    def test_closed_vocabulary(self):
        rows = self.results["rows"]
        self.assertEqual(len({r["word"] for r in rows}), 400)
        modes = self.results["modes"]
        for variant in ["short", "fixed"]:
            self.assertEqual(modes[variant]["family"], {"tp": 600, "fp": 0, "fn": 0})
            self.assertEqual(modes[variant]["role"], {"tp": 19800, "fp": 0, "fn": 0})
        self.assertEqual(modes["fixed"]["role_size_bits"], 0)
        self.assertEqual(modes["fixed"]["mean_size"], 50)
        self.assertAlmostEqual(modes["short"]["role_size_bits"], 0.5 - 0.75 * log2(0.75))
        self.assertEqual(modes["word"]["role_size_given_length_bits"], 0)
        self.assertGreater(modes["word"]["role_size_bits"], 0)
        self.assertEqual(modes["kl2"]["distinct_pairs"], 5036)
        self.assertEqual(modes["kl2"]["equal_length_pairs"], 14594)

    def test_spelling_and_mixed_corpus_controls(self):
        control = self.results["control"]
        self.assertEqual(control["literal_pairs"], 989)
        self.assertEqual(control["letters"]["prefix_matches"], 989)
        self.assertEqual(control["kl2"]["prefix_matches"], 989)
        self.assertEqual(control["letters"]["distinct_pairs"], 0)
        self.assertEqual(control["kl2"]["distinct_pairs"], 2013002)
        self.assertEqual(control["kl2"]["equal_length_pairs"], 6140705)
        self.assertEqual(control["known"], 377)
        self.assertTrue(control["fixed"]["membership_separated"])
        p = control["known"] / control["words"]
        self.assertAlmostEqual(control["fixed"]["membership_bits"], -p*log2(p) - (1-p)*log2(1-p))
        self.assertFalse(control["padding"]["32"]["membership_separated"])
        self.assertGreater(control["padding"]["32"]["membership_bits"], 0)
        self.assertEqual(control["padding"]["64"]["membership_bits"], 0)
        self.assertEqual(control["padding"]["64"]["distinct_pairs"], 0)

    def test_padding_boundary_depends_on_context(self):
        sentences = self.results["sentences"]
        for left, right in zip(sentences[::2], sentences[1::2], strict=True):
            self.assertEqual(len(left["message"]), len(right["message"]))
            self.assertNotEqual(left["packet_chars"], right["packet_chars"])
        for step in ("16", "32", "64"):
            sizes = [r["padded_chars"][step] for r in sentences]
            self.assertEqual(sizes[0], sizes[1])
            self.assertEqual(sizes[2] == sizes[3], step != "16")
            self.assertNotEqual(sizes[4], sizes[5])

    def test_reproducible_cli_and_unicode_demo(self):
        def cli(*args):
            return subprocess.check_output(
                [sys.executable, "-B", "-m", "kl3_lab", *args], cwd=ROOT, encoding="utf-8"
            )
        self.assertEqual(json.loads(cli("--json")), self.results)
        message = "We went. Привет! 🐾"
        self.assertIn(repr(message), cli("--text", message))
        self.assertIn("KL3: leru\n", cli("--short", "--text", "go"))

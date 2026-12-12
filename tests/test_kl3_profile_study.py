import contextlib
from io import StringIO
import math
import sys
import unittest
from unittest.mock import patch

from kl3_lab.__main__ import main
from kl3_lab.defense import examples, packet_check
from kl3_lab.experiment import DEMO_KEY
from kl3_lab.phonetics import PROFILES
from kl3_lab.productive import ProductiveKL3
from kl3_lab.profile_study import _statistics, compatible, recognition


class ProfileStudyTests(unittest.TestCase):
    def test_public_observer_does_not_need_a_key(self):
        self.assertEqual(compatible("fevetemu"), set(PROFILES))
        self.assertEqual(compatible("fevetemu", 0), {"initial", "heavy"})
        self.assertEqual(compatible("fevetemu", 2), {"penult"})
        self.assertEqual(compatible("fevetemu", 3), {"final"})
        for profile in PROFILES.values():
            for parts in ((), ("mar",), ("mar", ""), ("fk", "la")):
                self.assertFalse(profile.accepts(parts))

    def test_bounds_and_unique_identifications_are_separate(self):
        trials = [(p, frozenset(PROFILES)) for p in PROFILES]
        stats = _statistics(trials)
        self.assertEqual((stats["lower_bound_bits"], stats["uniform_guess_success"]), (0, 0.25))
        trials[0] = ("initial", frozenset({"initial"}))
        stats = _statistics(trials)
        self.assertEqual(stats["unique"], 1)
        self.assertEqual(stats["uniform_guess_success"], 7 / 16)
        self.assertEqual(stats["lower_bound_bits"], 0.5)

    def test_balanced_small_study(self):
        with self.assertRaises(ValueError):
            recognition(0)
        data = recognition(1)
        self.assertCountEqual(data["keys"].values(), PROFILES.keys())
        self.assertEqual(len(set().union(*data["batches"])), 170)
        for channel in data["channels"].values():
            previous = 0
            for row in channel.values():
                self.assertEqual(row["trials"], 40)
                self.assertEqual(sum(row["remaining"].values()), 40)
                self.assertGreaterEqual(row["unique"], previous)
                previous = row["unique"]
                self.assertLessEqual(row["lower_bound_bits"], row["profile_bits"] + 1e-10)
                self.assertTrue(math.isfinite(row["uniform_guess_success"]))
        for n, text in data["channels"]["spelling"].items():
            marked = data["channels"]["stress"][n]
            self.assertGreaterEqual(marked["unique"], text["unique"])
            self.assertGreaterEqual(marked["lower_bound_bits"], text["lower_bound_bits"])

    def test_defense_examples(self):
        for name in PROFILES:
            codec = ProductiveKL3(DEMO_KEY, phonetic=name)
            rows, word, other, edited, result = examples(codec)
            self.assertEqual(len(rows[0][1]), len(rows[1][1]))
            self.assertEqual(edited, word[:-1] + other[-1])
            self.assertEqual(result, "went")
        self.assertEqual(packet_check(), (59, True, True))

    def test_cli_examples_and_invalid_options(self):
        def cli(*args):
            stream = StringIO()
            with patch.object(sys, "argv", ["kl3_lab", *args]), contextlib.redirect_stdout(stream):
                main()
            return stream.getvalue()
        self.assertIn("fe.ve.te.ˈmu", cli("--phonetic", "--lemma", "flarn"))
        output = cli("--phonetic", "initial", "--text", "Flarn. 42")
        self.assertIn("LUN-tef-lo", output)
        self.assertIn("Recovered: 'Flarn. 42'", output)
        for args in (("--phonetic", "--syllabic"), ("--phonetic", "final", "--json"),
                     ("--ask-key",), ("--wav", "test.wav"), ("--phonetic", "--short", "--text", "")):
            with self.subTest(args=args), self.assertRaises(SystemExit), contextlib.redirect_stderr(StringIO()):
                cli(*args)

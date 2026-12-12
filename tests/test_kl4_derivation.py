import itertools
import random
import string
import unittest

from kl4_lab.derivation import KINDS, analyse_word, derive


class DerivationTests(unittest.TestCase):
    def test_kind_indices_are_stable(self):
        self.assertEqual(KINDS, (
            "base", "agent", "agents", "ing", "ful", "less", "ness", "ly", "able",
            "plural", "past", "third", "participle",
        ))

    def test_families(self):
        for lemma, words in (
            ("teach", dict(base="teach", agent="teacher", agents="teachers", ing="teaching",
                           past="taught", third="teaches", able="teachable")),
            ("help", dict(base="help", ful="helpful", less="helpless", agent="helper")),
            ("write", dict(agent="writer", agents="writers", ing="writing",
                           past="wrote", participle="written")),
            ("happy", dict(ness="happiness", ly="happily")),
            ("study", dict(ing="studying", past="studied", third="studies")),
            ("run", dict(agent="runner", agents="runners", ing="running", past="ran")),
            ("use", dict(ful="useful", less="useless", able="usable", agent="user")),
            ("move", dict(able="movable", agent="mover")),
            ("change", dict(able="changeable")),
            ("play", dict(agent="player", ful="playful")),
            ("beauty", dict(ful="beautiful")),
            ("quick", dict(ly="quickly")),
            ("gentle", dict(ly="gently")),
            ("simple", dict(ly="simply")),
            ("true", dict(ly="truly")),
            ("child", dict(plural="children")),
            ("box", dict(plural="boxes")),
            ("cat", dict(plural="cats")),
            ("city", dict(plural="cities")),
            ("quiz", dict(plural="quizzes")),
        ):
            for kind, word in words.items():
                with self.subTest(word=word):
                    self.assertEqual(derive(lemma, kind), word)
                    self.assertEqual(analyse_word(word), (lemma, kind))

    def test_productive_spelling_for_novel_bases(self):
        for lemma, kind, expected in (
            ("glorp", "agent", "glorper"),
            ("glorp", "agents", "glorpers"),
            ("glorp", "past", "glorped"),
            ("glorp", "ing", "glorping"),
            ("glorp", "ful", "glorpful"),
            ("glorp", "able", "glorpable"),
            ("glorp", "less", "glorpless"),
            ("blimsy", "ness", "blimsiness"),
            ("blimsy", "ly", "blimsily"),
            ("zup", "agent", "zupper"),
            ("zup", "ing", "zupping"),
            ("zup", "past", "zupped"),
            ("zape", "agent", "zaper"),
            ("zape", "ing", "zaping"),
            ("tranic", "agent", "tranicker"),
        ):
            with self.subTest(word=expected):
                self.assertEqual(derive(lemma, kind), expected)
                self.assertEqual(analyse_word(expected), (lemma, kind))

    def test_homographs_can_be_requested_explicitly(self):
        for word, preferred, alternate in (
            ("taught", ("teach", "past"), ("teach", "participle")),
            ("studies", ("study", "third"), ("study", "plural")),
            ("teachers", ("teach", "agents"), ("teacher", "plural")),
            ("run", ("run", "base"), ("run", "participle")),
            ("glorps", ("glorp", "plural"), ("glorp", "third")),
        ):
            with self.subTest(word=word):
                self.assertEqual(derive(*preferred), word)
                self.assertEqual(derive(*alternate), word)
                self.assertEqual(analyse_word(word), preferred)

    def test_conservative_guesses(self):
        for word in ("a an the i you he she her hers his these its ours theirs us this is "
                     "was yes as unless ever only never other after under mother water "
                     "red thing king news series").split():
            with self.subTest(word=word):
                self.assertEqual(analyse_word(word), (word, "base"))

    def test_spelling_round_trip_including_ambiguous_suffixes(self):
        def check(word):
            self.assertEqual(derive(*analyse_word(word)), word, word)

        for length in (1, 2, 3):
            for letters in itertools.product(string.ascii_lowercase, repeat=length):
                check("".join(letters))
        rng = random.Random(474)
        for _ in range(150):
            lemma = "".join(rng.choices(string.ascii_lowercase, k=rng.randint(1, 80)))
            for kind in KINDS:
                check(derive(lemma, kind))
            for suffix in ("ing", "ed", "ers", "ies", "zzes", "able", "ful", "ily", "ness"):
                check(lemma + suffix)

    def test_validation(self):
        for word in (None, 42, [], b"test", "", "Teach", "word\n", "two words", "t3", "can't",
                     "x-ray", "café", "идти"):
            with self.subTest(word=word):
                with self.assertRaises(ValueError):
                    analyse_word(word)
                with self.assertRaises(ValueError):
                    derive(word, "base")
        for kind in (None, [], "", "root", "Agent", "past "):
            with self.assertRaises(ValueError):
                derive("teach", kind)


if __name__ == "__main__":
    unittest.main()

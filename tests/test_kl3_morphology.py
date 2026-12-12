from pathlib import Path
import unittest

from kl3_lab import verbs
from kl3_lab.morphology import Analysis, analyse, paradigm


INVENTORY = Path(__file__).resolve().parents[1] / "data" / "vocabulary_en_v1.txt"


class MorphologyTests(unittest.TestCase):
    def test_new_verbs_follow_spelling_rules(self):
        examples = (
            ("flarn", "flarned", "flarning", "flarns"),
            ("hike", "hiked", "hiking", "hikes"),
            ("zop", "zopped", "zopping", "zops"),
            ("rely", "relied", "relying", "relies"),
            ("wish", "wished", "wishing", "wishes"),
            ("panic", "panicked", "panicking", "panics"),
            ("quiz", "quizzed", "quizzing", "quizzes"),
            ("dye", "dyed", "dyeing", "dyes"),
            ("obey", "obeyed", "obeying", "obeys"),
            ("free", "freed", "freeing", "frees"),
            ("vie", "vied", "vying", "vies"),
            ("admit", "admitted", "admitting", "admits"),
        )
        for expected in examples:
            with self.subTest(lemma=expected[0]):
                generated = paradigm(expected[0])
                self.assertEqual(generated.kind, "predicted")
                self.assertEqual(tuple(word for _, word in generated.forms()), expected)

    def test_existing_forms_take_priority_over_guesses(self):
        for verb in verbs():
            self.assertEqual(paradigm(verb.base), verb)
            for role, word in verb.forms():
                with self.subTest(word=word):
                    self.assertEqual(analyse(word), Analysis(verb.base, role))

    def test_guess_from_one_word(self):
        for word, lemma, role in (
            ("flarning", "flarn", "ing"),
            ("zopped", "zop", "past"),
            ("relies", "rely", "third"),
            ("panicked", "panic", "past"),
            ("quizzes", "quiz", "third"),
            ("dyeing", "dye", "ing"),
            ("flarn", "flarn", "base"),
        ):
            with self.subTest(word=word):
                self.assertEqual(analyse(word), Analysis(lemma, role))

    def test_generation_can_be_ambiguous_even_when_spelling_is_reversible(self):
        self.assertEqual(paradigm("ax").third, "axes")
        self.assertEqual(paradigm("axe").third, "axes")
        self.assertEqual(analyse("axes"), Analysis("ax", "third"))
        self.assertNotEqual(analyse(paradigm("axe").third).lemma, "axe")

    def test_guesses_reproduce_the_full_inventory(self):
        words = INVENTORY.read_text(encoding="ascii").splitlines()
        self.assertEqual(len(words), 10_000)
        for word in words:
            lemma, role = analyse(word)
            self.assertEqual(dict(paradigm(lemma).forms())[role], word)

    def test_requires_one_lowercase_ascii_word(self):
        for function in (paradigm, analyse):
            for invalid in (None, 42, b"walk", [], "", " go", "go\n", "I go", "GO",
                            "can't", "e-mail", "abc123", "a_b", "élire", "идти"):
                with self.subTest(function=function.__name__, value=invalid):
                    with self.assertRaises(ValueError):
                        function(invalid)


if __name__ == "__main__":
    unittest.main()

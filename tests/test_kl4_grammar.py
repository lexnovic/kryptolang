from itertools import product
import unittest

from kl4_lab import KL4, MODELS, Verb
from kl4_lab.derivation import KINDS
from kl4_lab.grammar import Grammar, NUMBERS, ORDERS, TENSES


class GrammarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.auto = KL4("kryptolang-demo")
        cls.codecs = {name: KL4("kl4-demo", model=name) for name in MODELS}

    def test_auto_selection_vectors(self):
        for suffix, model, expected in (
            ("000", "analytic", "o vy pa zabevemo Dyluko."),
            ("002", "fusional", "i Qudopi xoravezily."),
            ("003", "agglutinative", "y kalfucmyle Gofapy."),
        ):
            codec = KL4("kl4-study-v1-" + suffix)
            self.assertEqual(codec.grammar.model, model)
            self.assertEqual(codec.translate("She walked."), expected)
            self.assertEqual(codec.translate_back(expected), "She walked.")
        with self.assertRaises(ValueError):
            KL4("demo", model="unknown")
        with self.assertRaises(ValueError):
            KL4("")

    def test_key_space_includes_all_orders_and_polarity_options(self):
        grammars = [Grammar.generate(bytes([n]) * 32) for n in range(128)]
        for attribute in ("order", "question_order", "dependent_order"):
            self.assertEqual({getattr(g, attribute) for g in grammars}, set(ORDERS))
        for attribute in ("polarity_agreement", "number_first", "negation_first",
                          "wh_first", "particles_first", "auxiliary_first"):
            self.assertEqual({getattr(g, attribute) for g in grammars}, {True, False})

    def test_word_families_use_one_stem(self):
        codec = self.auto
        for lemma in ("teach", "help", "flarn", "a", "z" * 129):
            family = codec.family(lemma)
            self.assertEqual(len(set(w for _, w in family.values())), len(KINDS))
            for kind, (english, word) in family.items():
                self.assertTrue(word.startswith(codec.stem(lemma)))
                self.assertEqual(codec.decode_word(word), (lemma, kind))
                self.assertEqual(codec.pronounce(word)[0].ipa.count("ˈ"), 1)
        for english in ("teach", "teacher", "teachers", "teaching", "taught"):
            self.assertTrue(codec.translate(english).startswith(codec.stem("teach")))

    def test_inflected_forms_are_injective_and_pronounceable(self):
        for model, codec in self.codecs.items():
            self.assertTrue(codec.grammar.polarity_agreement)
            for lemma in ("go", "walk", "flarn", "z" * 65):
                verbs = set()
                for t, n, neg in product(TENSES, NUMBERS, (False, True)):
                    form = codec.encode_verb(lemma, t, n, negative=neg)
                    self.assertEqual(codec.decode_verb(form), Verb(lemma, t, n, neg))
                    self.assertEqual(len(form.split()), (3 + neg) if model == "analytic" else 1)
                    self.assertEqual(len(codec.pronounce(form)), len(form.split()))
                    verbs.add(form)
                self.assertEqual(len(verbs), 12)
                self.assertFalse(verbs.intersection(w for _, w in codec.family(lemma).values()))
        with self.assertRaises(ValueError):
            self.auto.encode_verb("help", "present", "sg", negative=True)

    def test_order_is_sensitive_to_syntax_and_respects_groups(self):
        codec = self.auto
        text = "The cat sees the dog because he likes dogs. Why does she not help him?"
        main, dependent, question = codec.explain(text)
        self.assertEqual(main.target_roles, "OOSSV")
        self.assertEqual(dependent.target_roles, "SOV")
        self.assertTrue(dependent.dependent)
        self.assertEqual(question.target_roles, "WSNAVO")
        self.assertTrue(question.analysis.question)
        self.assertEqual(codec.translate_back(codec.translate(text)), text)
        self.assertEqual(codec.explain("Sam and Lily play.")[0].analysis.number, "pl")
        self.assertEqual(len(codec.explain("She walks and they sing.")), 2)

    def test_polarity_is_also_marked_on_the_verb_for_some_keys(self):
        for codec in self.codecs.values():
            for sentence in ("He does not help her.", "He doesn't help her."):
                item, = codec.explain(sentence)
                word = item.output[item.target_roles.index("V")]
                self.assertTrue(codec.decode_verb(word).negative)
                body = codec.translate(sentence)
                self.assertEqual(codec.translate_back(body), sentence)
                self.assertEqual(len(codec.speech(body)), len(body.split()))

    def test_recovery_cue_exception_and_substantive_saw(self):
        c = self.auto
        self.assertEqual(c.explain("She walked.")[0].cue, c.explain("They walk.")[0].cue)
        for text in ("I walk.", "He walks.", "She’s gone.", "They were working.",
                     "Has she taught?", "She will have been walking."):
            body = c.translate(text)
            self.assertEqual(c.translate_back(body), text)
            self.assertEqual(len(c.speech(body)), len(body.split()))
        saw, = c.explain("I saw a saw.")
        self.assertEqual(saw.analysis.lemma, "see")
        self.assertIn(c.encode_word("saw"), saw.output)

    def test_corrupted_shapes_rejected(self):
        c = self.auto
        for roles, form in (("SV", -1), ("SV", 5), ("V", 0), ("S" * 64 + "V", 1)):
            with self.assertRaises(ValueError):
                c.cues.encode(roles, form, False, False)
        for word in ("", "b", "123", "######", "xXxXxX", "a" * 6):
            with self.assertRaises(ValueError):
                c.decode_word(word)
            with self.assertRaises(ValueError):
                c.decode_verb(word)
        with self.assertRaises(ValueError):
            c.translate_back(c.explain("She walked.")[0].cue)
        with self.assertRaises(ValueError):
            c.translate_back("hello world")
        with self.assertRaises(ValueError):
            c.speech(c.translate("iPhone"))


if __name__ == "__main__":
    unittest.main()

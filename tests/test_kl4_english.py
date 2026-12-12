import unittest

from kl3_lab import verbs
from kl4_lab.english import Clause, parse_clause, surface


class EnglishClauseTests(unittest.TestCase):
    def check_clause(self, text, roles, lemma, form, tense, number="sg", question=False):
        words = text.split()
        clause = parse_clause(words)
        self.assertEqual(clause, Clause(tuple(roles), lemma, form, tense, number, question))
        self.assertEqual(len(clause.roles), len(words))
        self.assertEqual(clause.roles.count("V"), 1)
        self.assertIn("S", clause.roles)
        self.assertEqual(surface(lemma, form), words[clause.roles.index("V")].lower())

    def test_subject_number_survives_identical_verb_spelling(self):
        self.check_clause("She walked", "SV", "walk", "past", "past")
        self.check_clause("They walked", "SV", "walk", "past", "past", "pl")
        self.check_clause("The small dog chases cats", "SSSVO", "chase", "third", "present")
        self.check_clause("My children like music", "SSVO", "like", "base", "present", "pl")
        self.check_clause("Sam and Lily play", "SSSV", "play", "base", "present", "pl")

    def test_saw_as_subject_object_or_verb(self):
        self.check_clause("The saw cut wood", "SSVO", "cut", "past", "past")
        self.check_clause("The saw is sharp", "SSVO", "be", "third", "present")
        self.check_clause("I SAW a saw", "SVOO", "see", "past", "past")
        self.check_clause("They will saw wood", "SAVO", "saw", "base", "future", "pl")

    def test_read_depends_on_subject_time_and_auxiliary(self):
        self.check_clause("She read a book", "SVOO", "read", "past", "past")
        self.check_clause("We read daily", "SVO", "read", "base", "present", "pl")
        self.check_clause("We read yesterday", "SVO", "read", "past", "past", "pl")
        self.check_clause("Did he read", "ASV", "read", "base", "past", question=True)
        self.check_clause("They have read it", "SAVO", "read", "participle", "present", "pl")

    def test_questions_and_negation(self):
        self.check_clause("Why didn't she help him", "WASVO", "help", "base", "past", question=True)
        self.check_clause("Which book did the girl write", "WOASSV", "write", "base", "past", question=True)
        self.check_clause("She does not teach", "SANV", "teach", "base", "present")
        self.check_clause("They don’t sing", "SAV", "sing", "base", "present", "pl")
        self.check_clause("She won't go", "SAV", "go", "base", "future")
        self.assertTrue(parse_clause(["You", "walked"], question=True).question)

    def test_interrogative_subject_vs_object(self):
        self.check_clause("Who walked", "SV", "walk", "past", "past", question=True)
        self.check_clause("Who is driving the bus", "SAVOO", "drive", "ing", "present", question=True)
        self.check_clause("Who has written this", "SAVO", "write", "participle", "present", question=True)
        self.check_clause("Who did she see", "WASV", "see", "base", "past", question=True)
        self.check_clause("Who is the boy helping", "WASSV", "help", "ing", "present", question=True)

    def test_number_of_a_quantified_subject(self):
        self.check_clause("No one sang", "SSV", "sing", "past", "past")
        self.check_clause("The three boys run", "SSSV", "run", "base", "present", "pl")
        self.check_clause("Each of the boys runs", "SSSSV", "run", "third", "present")
        self.check_clause("Both of my friends glorp books", "SSSSVO", "glorp", "base", "present", "pl")
        self.check_clause("Two of us will walk", "SSSAV", "walk", "base", "future", "pl")

    def test_time_phrases_and_irregular_blow(self):
        self.check_clause("Last night we read", "OOSV", "read", "past", "past", "pl")
        self.check_clause("We read the last chapter", "SVOOO", "read", "base", "present", "pl")
        self.check_clause("Last week the wind blew", "OOSSV", "blow", "past", "past")
        self.check_clause("It has blown away", "SAVO", "blow", "participle", "present")

    def test_perfect_progressive_and_contracted_subjects(self):
        self.check_clause("She’s writing", "SV", "write", "ing", "present")
        self.check_clause("She's never gone", "SNV", "go", "participle", "present")
        self.check_clause("They're painting it", "SVO", "paint", "ing", "present", "pl")
        self.check_clause("She had taught us", "SAVO", "teach", "participle", "past")
        self.check_clause("I will not have been looking", "SANAAV", "look", "ing", "future")
        self.check_clause("We have flarned", "SAV", "flarn", "participle", "present", "pl")
        self.check_clause("He is zopping", "SAV", "zop", "ing", "present")

    def test_lexical_do_and_have(self):
        self.check_clause("She has a cat", "SVOO", "have", "third", "present")
        self.check_clause("I did my homework", "SVOO", "do", "past", "past")
        self.check_clause("What did he do", "WASV", "do", "base", "past", question=True)

    def test_all_kl3_verb_forms_survive(self):
        for verb in verbs():
            for form, spelling in verb.forms():
                with self.subTest(lemma=verb.base, form=form):
                    self.assertEqual(surface(verb.base, form), spelling)
        for lemma, word in (("write", "written"), ("sing", "sung"), ("hold", "held"), ("walk", "walked")):
            self.assertEqual(surface(lemma, "participle"), word)
        with self.assertRaises(ValueError):
            surface("write", "invalid")

    def test_incomplete_or_unsupported_input(self):
        for text in ("", "Hello", "The old saw", "Who", "Did she", "I am", "She did not",
                     "They will", "She did walked", "They are tired", "She walked!", "Мы шли"):
            with self.subTest(text=text):
                self.assertIsNone(parse_clause(text.split()))

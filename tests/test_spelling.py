import string
import unittest

from language_rules import SYLLABLES
from spelling import Spelling


class SpellingTests(unittest.TestCase):
    def setUp(self):
        self.sender = Spelling(b"key A")
        self.receiver = Spelling(b"key A")

    def test_exact_unicode_and_short_symbols(self):
        symbols = list(string.punctuation + string.whitespace + string.digits) + ["\r\n", "—"]
        unusual = ["", "Кот", "e\u0301", "é", "👩‍💻", "\0", "\ud800"]
        forms = []
        for token in symbols + unusual:
            with self.subTest(token=token):
                form = self.sender.encode(token)
                self.assertEqual(form[0], "i" if token in symbols else "a")
                self.assertEqual(self.receiver.decode(form), token)
                self.assertEqual(self.receiver.encode(token), form)
                forms.append(form)
        self.assertEqual(len(set(forms)), len(forms))

    def test_oov_authentication(self):
        form = self.sender.encode("out-of-vocabulary")
        with self.assertRaises(ValueError):
            Spelling(b"other key").decode(form)
        replacement = "pa" if form[1:3] != "pa" else "pi"
        with self.assertRaises(ValueError):
            self.receiver.decode("a" + replacement + form[3:])

    def test_noncanonical_spellings(self):
        form = self.sender.encode("")
        # A 16-byte ciphertext leaves two unused bits in the last base32 digit.
        bad_digit = SYLLABLES[SYLLABLES.index(form[-2:]) + 1]
        for altered in [form[:-2] + bad_digit, form.upper(), form + "p", "a", "igibberish"]:
            with self.subTest(form=altered), self.assertRaises(ValueError):
                self.receiver.decode(altered)

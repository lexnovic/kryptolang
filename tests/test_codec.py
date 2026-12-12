import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from kryptolang import Kryptolang


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = "  Вітаю, Warsaw! 👩🏽‍💻\r\nСлова\tCafe\u0301, CAFÉ.\n\n"


class CodecTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.codec = Kryptolang("прыклад ключа", vocabulary_size=100)

    def test_round_trip_exactly_preserves_input(self):
        for text in ("", " \r\n\t  ", SAMPLE, "...,?!", "a A a", "\x00A\x00"):
            with self.subTest(text=text):
                self.assertEqual(self.codec.decrypt(self.codec.encrypt(text)), text)

    def test_phrase_alone_can_be_read_by_a_fresh_recipient(self):
        key = "a phrase-only language"
        sender = Kryptolang(key, vocabulary_size=100)
        text = "water\t𐍈 Жырафа 👁️‍🗨️\r\n𐍈  CAFÉ!\x00"
        phrase = sender.translate(text)
        self.assertEqual(phrase, sender.encrypt(text).split(".", 2)[2])
        # Both endpoints of this bare kl1 example use the historical 100-word profile.
        program = (
            "import json, sys\n"
            "from kryptolang import Kryptolang\n"
            "key, phrase = json.load(sys.stdin)\n"
            "print(json.dumps(Kryptolang(key, 100).translate_back(phrase)))\n"
        )
        output = subprocess.check_output(
            [sys.executable, "-c", program],
            cwd=ROOT, input=json.dumps([key, phrase]), text=True, encoding="utf-8",
            env={**os.environ, "PYTHONHASHSEED": "72"},
        )
        self.assertEqual(json.loads(output), text)

    def test_unseen_words_have_the_same_form_in_any_context(self):
        # These two words collided in the earlier six-syllable OOV dictionary
        # for this passphrase, so one form depended on which words were present.
        words = ["новаслова34300", "новаслова53068"]
        combined = self.codec.build_lexicon("water " + " ".join(reversed(words)))
        self.assertNotEqual(combined[words[0]], combined[words[1]])
        for word in words:
            with self.subTest(word=word):
                self.assertEqual(self.codec.translate(word), combined[word])

    def test_recover_dictionary_for_a_new_vocabulary(self):
        text = "ńuma ñuma ńuma"
        dictionary = self.codec.build_lexicon(text)
        self.assertEqual(set(dictionary), {"ńuma", "ñuma"})
        self.assertEqual(len(set(dictionary.values())), 2)
        for root in dictionary.values():
            self.assertRegex(root, r"^[a-z]+$")
        self.assertEqual(dictionary, self.codec.build_lexicon("ñuma ńuma"))
        packet = self.codec.encrypt(text)
        body = packet.split(".", 2)[2].split()
        self.assertCountEqual(body, [dictionary["ńuma"], dictionary["ñuma"], dictionary["ńuma"]])
        self.assertEqual(self.codec.recover_lexicon(packet), dictionary)

    def test_repeated_encryption_refreshes_capsule_and_preserves_language(self):
        first = self.codec.encrypt(SAMPLE).split(".", 2)
        second = self.codec.encrypt(SAMPLE).split(".", 2)
        self.assertEqual(first[0], "kl1")
        self.assertEqual(first[0], second[0])
        self.assertNotEqual(first[1], second[1])
        self.assertEqual(first[2], second[2])

    def test_packet_uses_derived_grammar_including_final_short_block(self):
        words = ["word" + str(i) for i in range(self.codec.grammar.block_size + 2)]
        text = " ".join(words)
        dictionary = self.codec.build_lexicon(text)
        roots = [dictionary[word] for word in words]
        packet = self.codec.encrypt(text)
        body = packet.split(".", 2)[2].split()
        self.assertEqual(body, self.codec.grammar.encode_order(roots))
        self.assertEqual(self.codec.grammar.decode_order(body), roots)
        self.assertEqual(self.codec.decrypt(packet), text)

    def test_base_lists_are_nested_and_keyed(self):
        key = "common vocabulary"
        small = Kryptolang(key, 100).base_lexicon
        medium = Kryptolang(key, 1_000).base_lexicon
        large = Kryptolang(key, 10_000).base_lexicon
        self.assertEqual((len(small), len(medium), len(large)), (100, 1_000, 10_000))
        for shorter, longer in ((small, medium), (medium, large)):
            self.assertTrue(all(longer[token] == root for token, root in shorter.items()))
        self.assertEqual(len(set(large.values())), len(large))
        other = Kryptolang("another shared phrase", 100).base_lexicon
        self.assertEqual(set(small), set(other))
        self.assertNotEqual(small, other)

    def test_historical_1950_profile_is_its_own_list(self):
        key = "the two historical editions"
        sender = Kryptolang(key, 215)
        dictionary = sender.base_lexicon
        later = Kryptolang(key, 100).base_lexicon
        larger = Kryptolang(key, 1000).base_lexicon
        self.assertEqual(len(dictionary), 215)
        self.assertEqual(len(set(dictionary.values())), 215)
        self.assertEqual(list(dictionary)[:5], ["i", "thou", "he", "we", "ye"])
        self.assertIn("twenty", dictionary)
        self.assertNotIn("twenty", later)
        self.assertIn("moon", later)
        self.assertNotIn("moon", dictionary)
        self.assertTrue(all(root == larger[word] for word, root in dictionary.items()))
        original = "Thou and ye see twenty stars.\r\n"
        self.assertEqual(Kryptolang(key).decrypt(sender.encrypt(original)), original)

    def test_base_word_persists_across_documents_and_reader_infers_base_size(self):
        key = "common vocabulary"
        sender = Kryptolang(key, 1_000)
        receiver = Kryptolang(key)
        word = "water"
        self.assertIn(word, sender.base_lexicon)
        small = Kryptolang(key, 100).base_lexicon
        extra = next(token for token in sender.base_lexicon if token not in small and token.isalpha())
        text = f"{extra} {word} μέλισσα. {word}"
        lexicon = sender.build_lexicon(text)
        self.assertEqual(lexicon[word], sender.build_lexicon(word)[word])
        self.assertEqual(lexicon[word], sender.base_lexicon[word])
        self.assertEqual(lexicon[extra], sender.base_lexicon[extra])
        packet = sender.encrypt(text)
        self.assertEqual(receiver.decrypt(packet), text)
        self.assertEqual(receiver.recover_lexicon(packet), lexicon)

    def test_modified_message_is_rejected(self):
        version, capsule, body = self.codec.encrypt("one two three").split(".", 2)
        words = body.split()
        self.assertEqual(len(set(words)), 3)
        modified_bodies = (" ".join(reversed(words)), " ".join(words[:-1]), body.upper())
        midpoint = len(capsule) // 2
        different_char = "A" if capsule[midpoint] != "A" else "B"
        bad_capsule = capsule[:midpoint] + different_char + capsule[midpoint + 1:]
        invalid_packets = [
            f"{version}.{capsule}.{modified}" for modified in modified_bodies
        ] + [
            f"{version}.{bad_capsule}.{body}",
            f"{version}.!?.{body}",
            f"{version}.{capsule}",
            "unknown-format",
        ]
        for packet in invalid_packets:
            with self.subTest(packet=packet):
                with self.assertRaises(ValueError):
                    self.codec.decrypt(packet)

    def test_wrong_and_empty_keys_are_rejected(self):
        packet = self.codec.encrypt("Private example")
        wrong = Kryptolang("другая фраза")
        with self.assertRaises(ValueError):
            wrong.decrypt(packet)
        with self.assertRaises(ValueError):
            wrong.recover_lexicon(packet)
        with self.assertRaises(ValueError):
            Kryptolang("")

    def test_fresh_recipient_process_needs_only_key_and_packet(self):
        def run(program, payload, seed):
            output = subprocess.check_output(
                [sys.executable, "-c", program],
                cwd=ROOT,
                env={**os.environ, "PYTHONHASHSEED": str(seed)},
                input=json.dumps(payload),
                text=True,
                encoding="utf-8",
            )
            return json.loads(output)

        preamble = (
            "import json, sys\n"
            "from kryptolang import Kryptolang\n"
            "key, message = json.load(sys.stdin)\n"
            "codec = Kryptolang(key)\n"
        )
        key = "a shared phrase"
        packet, expected_dictionary = run(
            preamble + "print(json.dumps([codec.encrypt(message), codec.build_lexicon(message)]))",
            [key, SAMPLE],
            seed=1,
        )
        recovered, actual_dictionary = run(
            preamble + "print(json.dumps([codec.decrypt(message), codec.recover_lexicon(message)]))",
            [key, packet],
            seed=2,
        )
        self.assertEqual(recovered, SAMPLE)
        self.assertEqual(actual_dictionary, expected_dictionary)

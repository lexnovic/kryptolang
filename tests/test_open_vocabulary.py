import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from app import app
from kryptolang import Kryptolang


ROOT = Path(__file__).resolve().parents[1]
KEY = "kryptolang-demo"
PHRASE = "I flarn. Yesterday I flarned. Now I am flarning."
# Captured from the kl1 server before kl2 was introduced.
OLD_PACKET = (
    "kl1.AGQ7RqjCIOYdojJ4yp351b9ayulhMbCaK1RGUaMlO3H79Z0wEW-TyUG3f0SJBpoQP04."
    "likeku lupesa itekute Kirusi"
)


class OpenVocabularyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.codec = Kryptolang(KEY)

    def test_related_spellings_keep_the_same_root_across_messages(self):
        base = self.codec.translate("flarn")
        # Pin the wire spelling, so changes to the generator cannot silently
        # break an older kl2 translation while still passing a round trip.
        self.assertEqual(base, "ituoriuluitoomu")
        forms = self.codec.build_lexicon(PHRASE)
        self.assertEqual(forms["flarned"], base + "iri")
        self.assertEqual(forms["flarning"], base + "opi")
        other = Kryptolang("another language")
        self.assertNotEqual(base, other.translate("flarn"))
        for root in ("play", "Flarn", "velunari", "need"):
            for ending in ("ed", "ing"):
                with self.subTest(root=root, ending=ending):
                    word = root + ending
                    self.assertTrue(self.codec.translate(word).startswith(self.codec.translate(root)))
                    self.assertEqual(self.codec.translate_back(self.codec.translate(word)), word)
        self.assertEqual(self.codec.translate("FLARNING"), forms["flarning"].upper())

    def test_exact_unicode_case_whitespace_and_arbitrary_lengths(self):
        for text in ("", "\r\n\t ", "\x00\x00A\x00", PHRASE, "fLaRnEd FLARNING flarnING",
                     "  Кот 👩🏽‍💻\r\nCafe\u0301, CAFÉ \ud800!", "123abc\n...  42",
                     "a" * 2048, "reed" + "ed" * 300):
            with self.subTest(text=text[:40]):
                body = self.codec.translate(text)
                self.assertEqual(self.codec.translate_back(body), text)
                packet = self.codec.encrypt(text)
                self.assertEqual(self.codec.decrypt(packet), text)
                self.assertEqual(self.codec.recover_lexicon(packet), self.codec.build_lexicon(text))

    def test_bare_words_and_sealed_packets_are_validated(self):
        alternate = self.codec.translate("flarn") + self.codec.translate("e") + self.codec.translate("d")
        for invalid in ("?", "abc!", " ", alternate, self.codec.translate("flarn") + " "):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.codec.translate_back(invalid)
        packet = self.codec.encrypt(PHRASE)
        self.assertTrue(packet.startswith("kl2."))
        self.assertEqual(packet.count("."), 1)
        self.assertNotEqual(packet, self.codec.encrypt(PHRASE))
        with self.assertRaises(ValueError):
            Kryptolang("wrong key").decrypt(packet)
        changed = "A" if packet[10] != "A" else "B"
        for invalid in ("kl2.", packet + "=", packet[:-3], packet[:10] + changed + packet[11:]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.codec.decrypt(invalid)

    def test_fresh_receiver_with_only_program_key_and_message(self):
        program = (
            "import json, sys\n"
            "from pathlib import Path\n"
            "sys.path.insert(0, str(Path.cwd()))\n"
            "from kryptolang import Kryptolang\n"
            "key, message = json.load(sys.stdin)\n"
            "codec = Kryptolang(key)\n"
            "read = codec.decrypt if message.startswith('kl2.') else codec.translate_back\n"
            "print(json.dumps(read(message)))\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            for module in ("kryptolang.py", "open_vocabulary.py", "language_rules.py", "spelling.py"):
                shutil.copyfile(ROOT / module, Path(directory) / module)
            for message in (self.codec.encrypt(PHRASE), self.codec.translate(PHRASE)):
                output = subprocess.check_output(
                    [sys.executable, "-I", "-B", "-c", program], cwd=directory,
                    input=json.dumps([KEY, message]), text=True, encoding="utf-8",
                )
                self.assertEqual(json.loads(output), PHRASE)

    def test_http_default_language_and_saved_kl1_packet(self):
        client = app.test_client()
        payload = {"passphrase": KEY, "text": PHRASE}
        forms = client.post("/lexicon", json=payload).get_json()
        self.assertEqual(forms, {"format": "kl2", "lexicon": self.codec.build_lexicon(PHRASE)})
        self.assertEqual(client.post("/lexicon", json={"passphrase": KEY}).status_code, 400)
        self.assertEqual(client.post("/lexicon", json={**payload, "text": None}).status_code, 400)
        for send, read in (("encrypt", "decrypt"), ("translate", "translate_back")):
            result = client.post("/process", json={**payload, "operation": send}).get_json()["result"]
            if send == "encrypt":
                self.assertTrue(result.startswith("kl2."))
            response = client.post("/process", json={**payload, "operation": read, "text": result})
            self.assertEqual(response.get_json(), {"result": PHRASE})
        restored = client.post("/process", json={**payload, "operation": "decrypt", "text": OLD_PACKET})
        self.assertEqual(restored.get_json(), {"result": "I see fire."})
        self.assertEqual(self.codec.recover_lexicon(OLD_PACKET)["fire"], "lupesa")


if __name__ == "__main__":
    unittest.main()

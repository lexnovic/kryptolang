import unittest

from app import app
from kryptolang import Kryptolang


class ProcessApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.body = {"operation": "encrypt", "passphrase": "demo", "text": "You see fire"}

    def test_api_and_python_can_read_each_others_messages(self):
        plaintext = "You see fire.  Я вижу огонь!\r\nСимволы: 🐕 e\u0301."
        cipher = Kryptolang(self.body["passphrase"])

        response = self.client.post("/process", json={**self.body, "text": plaintext})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(cipher.decrypt(response.get_json()["result"]), plaintext)

        packet = cipher.encrypt(plaintext)
        response = self.client.post("/process", json={**self.body, "operation": "decrypt", "text": packet})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"result": plaintext})

    def test_empty_whitespace_and_error_like_plaintext_round_trip(self):
        for text in ("", " \t \n", "DECRYPT_ERROR: literal plaintext"):
            with self.subTest(text=text):
                response = self.client.post("/process", json={**self.body, "text": text})
                self.assertEqual(response.status_code, 200)
                packet = response.get_json()["result"]
                response = self.client.post("/process", json={**self.body, "operation": "decrypt", "text": packet})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.get_json(), {"result": text})

    def test_invalid_operation_and_fields_return_json_errors(self):
        invalid = [[], {**self.body, "operation": "unknown"}, {**self.body, "passphrase": "  "}]
        for field in self.body:
            invalid.append({k: v for k, v in self.body.items() if k != field})
            for value in (None, {}, []):
                invalid.append({**self.body, field: value})
        for payload in invalid:
            with self.subTest(payload=payload):
                response = self.client.post("/process", json=payload)
                self.assertEqual(response.status_code, 400)
                self.assertIsInstance(response.get_json()["error"], str)

    def test_malformed_json_is_rejected(self):
        response = self.client.post("/process", data="{", content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_packet_carries_nondefault_vocabulary_size(self):
        response = self.client.post("/process", json={**self.body, "vocabulary_size": 1000})
        self.assertEqual(response.status_code, 200)
        packet = response.get_json()["result"]
        response = self.client.post("/process", json={**self.body, "operation": "decrypt", "text": packet})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"result": self.body["text"]})

    def test_invalid_or_unexpected_vocabulary_size_is_rejected(self):
        for size in (True, None, "100", 100.0, 123):
            with self.subTest(size=size):
                response = self.client.post("/process", json={**self.body, "vocabulary_size": size})
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.get_json())
        response = self.client.post("/process", json={**self.body, "operation": "decrypt", "vocabulary_size": 100})
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_invalid_packet_and_wrong_key_return_json_errors(self):
        packet = Kryptolang(self.body["passphrase"]).encrypt(self.body["text"])
        for text in (packet, "", "invalid packet"):
            with self.subTest(text=text):
                response = self.client.post("/process", json={"operation": "decrypt", "passphrase": "wrong", "text": text})
                self.assertEqual(response.status_code, 400)
                self.assertIsInstance(response.get_json()["error"], str)
                self.assertNotIn("result", response.get_json())

    def test_kl1_lexicon_can_be_recreated_with_the_passphrase_and_profile(self):
        response = self.client.post("/lexicon", json={"passphrase": "demo", "vocabulary_size": 100})
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(body["vocabulary_size"], 100)
        self.assertEqual(len(body["lexicon"]), 100)
        self.assertEqual(body["lexicon"], Kryptolang("demo", 100).base_lexicon)
        self.assertTrue(all(isinstance(word, str) and isinstance(root, str) for word, root in body["lexicon"].items()))

    def test_invalid_lexicon_request_returns_json_error(self):
        for body in ({}, {"passphrase": 123}, {"passphrase": "demo", "vocabulary_size": False}):
            with self.subTest(body=body):
                response = self.client.post("/lexicon", json=body)
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.get_json())

    def test_api_supports_the_1950_profile(self):
        body = {"passphrase": "demo", "vocabulary_size": 215}
        response = self.client.post("/lexicon", json=body)
        self.assertEqual(response.status_code, 200)
        catalog = response.get_json()
        self.assertEqual(catalog["vocabulary_size"], 215)
        self.assertEqual(len(catalog["lexicon"]), 215)
        self.assertIn("thou", catalog["lexicon"])
        self.assertIn("ye", catalog["lexicon"])
        self.assertEqual(catalog["lexicon"], Kryptolang("demo", vocabulary_size=215).base_lexicon)
        response = self.client.post("/process", json={**body, "operation": "encrypt", "text": "You see fire."})
        self.assertEqual(response.status_code, 200)
        packet = response.get_json()["result"]
        response = self.client.post("/process", json={"passphrase": "demo", "operation": "decrypt", "text": packet})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"result": "You see fire."})


if __name__ == "__main__":
    unittest.main()

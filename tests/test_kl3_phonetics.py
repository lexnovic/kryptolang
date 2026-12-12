import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from kl3_lab import ProductiveKL3, ROLES


KEY = "kryptolang-demo"
PROFILES = ("initial", "penult", "final", "heavy")


class PhoneticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.codecs = {name: ProductiveKL3(KEY, phonetic=name) for name in PROFILES}
        cls.auto = ProductiveKL3(KEY, phonetic="auto")
        cls.original = ProductiveKL3(KEY, syllabic=True)

    def test_auto_selection_and_stable_spellings(self):
        self.assertEqual(self.auto.profile.id, "final")
        self.assertEqual(ProductiveKL3("demo", phonetic="auto").profile.id, "initial")
        self.assertEqual(self.auto.translate("flarned"), self.codecs["final"].translate("flarned"))
        for name, form in zip(PROFILES, ("lunteflo", "cervixko", "fevetemu", "qodifygo"), strict=True):
            codec = self.codecs[name]
            self.assertEqual(codec.profile.id, name)
            self.assertEqual(codec.translate("flarn"), form)
            self.assertEqual(codec.translate_back(form), "flarn")
        self.assertIsNone(self.original.profile)
        self.assertEqual(self.original.translate("flarn"), "zelehuce")
        self.assertEqual(self.original.translate_back("wehawope"), "sing")

    def test_stress_and_ipa_from_spelling_alone(self):
        for name, stress, ipa in (
            ("initial", 0, "ˈʃa.ɾɨ.ji.la"),
            ("penult", 2, "ʃa.rɛ.ˈɲi.la"),
            ("final", 3, "ʃa.rɨ.ji.ˈla"),
            ("heavy", 0, "ˈʃa.ɾɛ.ɲi.la"),
        ):
            reading = self.codecs[name].profile.read("CARYQILA")
            self.assertEqual(reading.syllables, ("ca", "ry", "qi", "la"))
            self.assertEqual((reading.stress, reading.ipa), (stress, ipa))
        heavy = self.codecs["heavy"].profile.read("Nomartanlilo")
        self.assertEqual(heavy.marked, "no-mar-TAN-li-lo")
        self.assertEqual(heavy.ipa, "no.maɾ.ˈtan.li.lo")

    def test_cluster_rules_and_excluded_consonants(self):
        for name, omitted in zip(PROFILES, "xwjh", strict=True):
            profile = self.codecs[name].profile
            self.assertEqual(profile.read("lomartuma").syllables, ("lo", "mar", "tu", "ma"))
            for bad in ("lommuru", "lopturu", "losjuru", "lodfuru", omitted + "omaru",
                        "lomart", "lo-maru", "lomarué", "lomrtu", "loaupu"):
                with self.subTest(profile=name, form=bad), self.assertRaises(ValueError):
                    profile.read(bad)
        self.assertEqual(self.codecs["penult"].profile.read("loxturu").marked, "lox-TU-ru")
        with self.assertRaises(ValueError):
            self.codecs["heavy"].profile.read("loxturu")

    def test_long_lemmas_keep_syllable_boundaries_and_original_lengths(self):
        for n in (1, 5, 6, 9, 63, 64, 65, 128, 129):
            lemma = ("zalm" * n)[:n]
            width = len(self.original.encode_form(lemma, "ing"))
            for name, codec in self.codecs.items():
                with self.subTest(profile=name, length=n):
                    form = codec.encode_form(lemma, "ing")
                    reading = codec.profile.read(form)
                    self.assertEqual(len(form), width)
                    self.assertEqual("".join(reading.syllables), form)
                    self.assertEqual(reading.ipa.count("ˈ"), 1)
                    self.assertEqual(codec.decode_form(form), (lemma, "ing"))

    def test_case_and_literal_round_trip(self):
        text = "I went, Flarn flarned FLARNING. MiXeD\t42 🐾\r\nПривет!\x00"
        for codec in self.codecs.values():
            form = codec.translate("flarn")
            self.assertEqual(codec.translate("Flarn"), form.capitalize())
            self.assertEqual(codec.translate("FLARN"), form.upper())
            body = codec.translate(text)
            self.assertTrue(body.isascii())
            self.assertEqual(codec.translate_back(body), text)

    def test_unknown_profile_and_conflicting_formats(self):
        for options in (dict(phonetic=""), dict(phonetic="unknown"),
                        dict(phonetic="auto", siv=True), dict(phonetic="initial", syllabic=True)):
            with self.subTest(options=options), self.assertRaises(ValueError):
                ProductiveKL3(KEY, **options)

    def test_valid_role_substitution_is_unauthenticated(self):
        for codec in self.codecs.values():
            forms = [codec.encode_form("flarn", role) for role in ROLES]
            self.assertEqual(len({form[:-1] for form in forms}), 1)
            self.assertEqual(len({form[-1] for form in forms}), 4)
            altered = codec.translate("go")[:-1] + codec.translate("flarned")[-1]
            self.assertEqual(codec.decode_form(altered), ("go", "past"))
            self.assertEqual(codec.translate_back(altered), "went")
            with self.assertRaises(ValueError):
                codec.decode_form(altered[:-1] + "y")

    def test_auto_receiver_in_fresh_process(self):
        message = "We flarned. THEY went zorpulating!\r\n🐾"
        program = (
            "import json, sys\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "from kl3_lab import ProductiveKL3\n"
            "codec = ProductiveKL3(sys.argv[2], phonetic='auto')\n"
            "print(json.dumps(codec.translate_back(sys.stdin.read())))"
        )
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.check_output(
                [sys.executable, "-I", "-B", "-c", program, str(Path(__file__).resolve().parents[1]), KEY],
                cwd=tmp, input=self.auto.translate(message), text=True, encoding="ascii",
            )
        self.assertEqual(json.loads(result), message)


if __name__ == "__main__":
    unittest.main()

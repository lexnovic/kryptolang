import importlib.util
import io
import unittest
import wave

from kl3_lab.voice import _phonemes, render_wav


class VoiceTests(unittest.TestCase):
    def test_explicit_phones_and_syllable_stress(self):
        self.assertEqual(_phonemes("lo.ˈmar.tu"), b"[[lo|m'aR|tu]]")
        self.assertEqual(_phonemes("ˈʃɨt.ʒɛ.ɲa.ɾə"), b"[[S'yt|ZE|n^a|*@]]")

    def test_malformed_ipa_is_rejected_before_rendering(self):
        for words in ([], ["la"], ["ˈla.ˈka"], ["ˈla..ku"], ["ˈlaa"], ["ˈla]]"]):
            with self.subTest(words=words), self.assertRaises(ValueError):
                render_wav(words)

    def test_optional_renderer(self):
        words = ["lo.ˈmar.tu", "ˈwen.du"]
        if importlib.util.find_spec("espeakng_loader") is None:
            with self.assertRaisesRegex(RuntimeError, "espeakng-loader"):
                render_wav(words)
            return
        with wave.open(io.BytesIO(render_wav(words)), "rb") as wav:
            self.assertEqual((wav.getnchannels(), wav.getsampwidth()), (1, 2))
            samples = wav.readframes(wav.getnframes())
            pieces = samples.split(bytes(2 * round(wav.getframerate() * 0.24)))
            self.assertEqual(len(pieces), 2)
            self.assertTrue(all(any(piece) for piece in pieces))

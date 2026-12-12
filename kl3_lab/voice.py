"""Optional offline eSpeak NG rendering of stressed KL3 IPA syllables."""

import ctypes as ct
from functools import lru_cache
import io
from pathlib import Path
import threading
import wave


_VOWELS = "aeiouɨɛə"
_PHONES = {c: c for c in "aeioubdfghjklmnpstvwxz"}
_PHONES.update({"ɡ": "g", "r": "R", "ɾ": "*", "ɲ": "n^", "ʃ": "S", "ʒ": "Z",
                "ɨ": "y", "ɛ": "E", "ə": "@"})
_LOCK = threading.Lock()  # eSpeak has one process-wide callback and voice.


def _phonemes(word):
    """Translate KL3 stress before a syllable to eSpeak stress on the nucleus."""
    if not isinstance(word, str) or word.count("ˈ") != 1:
        raise ValueError("Each IPA word needs exactly one primary stress marker.")
    parts = []
    for syllable in word.split("."):
        stress = syllable.startswith("ˈ")
        sounds = syllable.removeprefix("ˈ")
        if any(c not in _PHONES for c in sounds) or sum(c in _VOWELS for c in sounds) != 1:
            raise ValueError(f"Invalid KL3 IPA syllable {syllable!r}.")
        parts.append("".join(("'" if stress and c in _VOWELS else "") + _PHONES[c] for c in sounds))
    # The boundary blocks unwanted affricates, e.g. /t.s/ becoming /ts/.
    return ("[[" + "|".join(parts) + "]]").encode("ascii")


@lru_cache(maxsize=1)
def _engine():
    try:
        import espeakng_loader as loader
    except ImportError as error:
        raise RuntimeError("Audio requires the optional package espeakng-loader==0.2.4.") from error

    lib = ct.CDLL(loader.get_library_path())
    samples = bytearray()

    @ct.CFUNCTYPE(ct.c_int, ct.c_void_p, ct.c_int, ct.c_void_p)
    def receive(pointer, count, events):
        if pointer and count:
            samples.extend(ct.string_at(pointer, 2 * count))
        return 0

    # espeak/speak_lib.h uses synchronous output mode 2. Bit 15 makes a
    # missing data directory return an error instead of exiting Python.
    path = str(Path(loader.get_data_path()).parent).encode("utf-8")
    rate = lib.espeak_Initialize(2, 0, path, 0x8000)
    if rate <= 0 or lib.espeak_SetVoiceByName(b"ro+m3") or lib.espeak_SetParameter(1, 142, 0):
        raise RuntimeError("Could not initialize the eSpeak NG phoneme voice.")
    lib.espeak_SetSynthCallback.restype = None
    lib.espeak_SetSynthCallback(receive)
    lib.espeak_Synth.argtypes = (ct.c_char_p, ct.c_size_t, ct.c_uint, ct.c_int,
                                ct.c_uint, ct.c_uint, ct.c_void_p, ct.c_void_p)
    return lib, rate, samples, receive  # Keep the C callback alive.


def render_wav(words: list[str]) -> bytes:
    """Render e.g. ["lo.ˈmar.tu", "ˈwen.du"] as mono 16-bit PCM with short gaps."""
    if not words or isinstance(words, str):
        raise ValueError("Expected a nonempty list of IPA words.")
    utterances = [_phonemes(word) for word in words]
    output = io.BytesIO()
    with _LOCK:
        lib, rate, samples, _callback = _engine()
        with wave.open(output, "wb") as stream:
            stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            for i, text in enumerate(utterances):
                stream.writeframesraw(bytes(2 * round(rate * (0.25 if i else 0.04))))
                samples.clear()
                # UTF-8 + explicit phonemes. Supply our own silence between words.
                if lib.espeak_Synth(text, len(text) + 1, 0, 1, 0, 0x101, None, None) or not samples:
                    raise RuntimeError("eSpeak NG did not render the requested word.")
                stream.writeframesraw(samples)
            stream.writeframesraw(bytes(2 * round(rate * 0.1)))
    return output.getvalue()

"""Short, offline demonstration for the cryptography talk. All data is public."""

import base64

from cryptography.exceptions import InvalidTag

from kryptolang import Kryptolang

from .experiment import DEMO_KEY, packet_size
from .productive import ProductiveKL3


def examples(codec):
    rows = []
    for text in ("go go", "go do"):
        body = codec.translate(text)
        first, second = body.split()
        guess = "go go" if first == second else "go do"
        if guess != text or codec.translate_back(body) != text:
            raise ValueError("Unexpected result in the two-message experiment.")
        rows.append((text, body, guess))
    # Copy a known past-tense marker, without consulting the decoder.
    original = codec.translate("go")
    other = codec.translate("did")
    edited = original[:-1] + other[-1]
    return rows, original, other, edited, codec.translate_back(edited)


def packet_check():
    """Use the existing KL2 packet API on a fixed, local test message."""
    transport = Kryptolang(DEMO_KEY)
    message = "go go"
    one = transport.encrypt(message)
    two = transport.encrypt(message)
    if any(transport.decrypt(packet) != message for packet in (one, two)):
        raise ValueError("The original test packet did not round-trip.")
    if len(one) != packet_size(transport.translate(message)):
        raise ValueError("KL2 length model mismatch.")
    prefix, data = one.split(".")
    raw = bytearray(base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)))
    raw[12] ^= 1  # First byte of the sealed translation, after the nonce.
    changed = prefix + "." + base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
    try:
        transport.decrypt(changed)
    except ValueError as exc:
        if not isinstance(exc.__cause__, InvalidTag):
            raise
        return len(one), one != two, True
    return len(one), one != two, False


def main():
    for name, options in (("Syllabic", {"syllabic": True}), ("Phonetic", {"phonetic": "auto"})):
        codec = ProductiveKL3(DEMO_KEY, **options)
        rows, word, other, edited, result = examples(codec)
        print(f"KL3 {name}  |  {DEMO_KEY}")
        for text, body, guess in rows:
            print(f"{text} -> {body}  |  guess = {guess}")
        print(f"go -> {word}, did -> {other}")
        print(f"{word} -> {edited} -> {result}\n")
    length, distinct, rejected = packet_check()
    print(f"KL2  |  go go  |  {length} characters")
    print("Different packets on repetition:", distinct)
    print("One-bit edit rejected by AES-GCM:", rejected)


if __name__ == "__main__":
    main()

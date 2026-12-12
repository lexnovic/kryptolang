"""Show two independent participants using the same Kryptolang vocabulary."""

import argparse
from getpass import getpass

from kryptolang import Kryptolang, VOCABULARY_SIZES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--size", type=int, choices=VOCABULARY_SIZES,
        help="Select an older kl1 vocabulary profile. The default kl2 language has an open vocabulary.",
    )
    parser.add_argument("--text", default="I flarn. Yesterday I flarned. Now I am flarning.")
    parser.add_argument("--ask-key", action="store_true", help="Prompt for a passphrase instead of using the public demo key.")
    args = parser.parse_args()
    passphrase = getpass("Passphrase: ") if args.ask_key else "kryptolang-demo"

    sender = Kryptolang(passphrase, vocabulary_size=args.size)
    receiver = Kryptolang(passphrase, vocabulary_size=args.size)
    if args.size is None:
        print("kl2 open vocabulary")
        for token, form in sender.build_lexicon(args.text).items():
            print(f"  {token!r} -> {form}")
    else:
        lexicon = sender.base_lexicon
        print(f"kl1 shared vocabulary: {len(lexicon)} words")
        for word in ("i", "see", "fire", "water"):
            print(f"  {word} -> {lexicon[word]}")
    grammar = sender.grammar
    print(f"Word order: blocks of {grammar.block_size}, rotate left by {grammar.rotation}, reverse={grammar.reverse}")
    body = sender.translate(args.text)
    recovered = receiver.translate_back(body)
    print(f"Input:      {args.text!r}")
    print(f"Kryptolang: {body!r}")
    print(f"Recovered:  {recovered!r}")

    packet = sender.encrypt(args.text)
    print(f"Packet:     {packet}")
    packet_receiver = Kryptolang(passphrase)
    if recovered != args.text or packet_receiver.decrypt(packet) != args.text:
        raise SystemExit("Round-trip verification failed.")
    print("Both the bare translation and the authenticated packet recovered the exact input.")


if __name__ == "__main__":
    main()

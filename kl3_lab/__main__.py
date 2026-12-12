"""Run the public morphology experiment or translate an example offline."""

import argparse
from getpass import getpass
import json
from pathlib import Path
import sys

from .experiment import DEMO_KEY, run
from .generalization import run_productive
from .language import KL3
from .lengths import run_lengths
from .morphology import analyse, paradigm
from .productive import ProductiveKL3


def _show_sizes(name, data, field):
    pairs = f"{data['distinct_pairs']}/{data['equal_length_pairs']}"
    line = f"{name:<16}{data['mean_size']:>9.3f} {pairs:>20} {data[field]:>12.6f}"
    if "role_size_given_length_bits" in data:
        line += f" {data['role_size_given_length_bits']:>12.6f}"
    print(line)


def summary(result):
    print("One word per packet, equally weighted. Sizes model the KL2 envelope.")
    print("\n400 forms / 100 verbs                 Bare translation")
    print("Mode              Lemma TP/FP/FN    Role TP/FP/FN      Base-past matches (reg/irreg)")
    for mode in ("kl2", "short", "fixed"):
        data = result["modes"][mode]
        family = "/".join(map(str, data["family"].values()))
        role = "/".join(map(str, data["role"].values()))
        matches = f"{data['regular_past_matches']}/50, {data['irregular_past_matches']}/50"
        print(f"{mode:<16}{family:>16}{role:>17}      {matches}")
    print("\nPayload         Avg chars    Distinct/equal-len    Role bits   Given len")
    for mode, data in result["modes"].items():
        _show_sizes(mode, data, "role_size_bits")

    control = result["control"]
    print(f"\n10,000 words / {control['known']} in KL3. Literal stem pairs: {control['literal_pairs']}.")
    print("Payload         Avg chars    Distinct/equal-len  Member bits")
    for mode in ("word", "kl2", "letters", "fixed"):
        _show_sizes(mode, control[mode], "membership_bits")
    for step, data in control["padding"].items():
        _show_sizes("fixed pad " + step, data, "membership_bits")
    print("Stem matches: KL2 {}, letters {}.".format(
        control["kl2"]["prefix_matches"], control["letters"]["prefix_matches"]))
    print("\nKL3 fixed                 No pad   Pad 16   Pad 32   Pad 64")
    for row in result["sentences"]:
        padded = "".join(f"{size:>9}" for size in row["padded_chars"].values())
        print(f"{row['message']:<24}{row['packet_chars']:>8}{padded}")
    print("word = UTF-8, letters = KL2 per byte, short/fixed = KL3. See kl3_lab/REPORT.md.")


def productive_summary(result):
    print("New verbs       Generated      Past    Guessed lemma + role")
    for kind, group in result["groups"].items():
        generated = f"{group['generated']}/{group['derived']}"
        past = f"{group['past']}/{group['lemmas']}"
        print(f"{kind:<14}{generated:>11}{past:>10}    {group['analysed']}/{group['forms']}")
    print(f"Verified both translations of all {len(result['rows'])} spellings.")
    print("\nBare translation, pair counts as TP/FP/FN")
    print("Root                 Lemma          Role       First letter")
    for mode in ("compact", "siv"):
        counts = result["modes"][mode]
        print(f"{mode:<12}" + "".join(
            "/".join(map(str, counts[name].values())).rjust(15) for name in ("family", "role", "initial")
        ))
    print("\nModeled packets, one word each. Padded = compact in eight-letter buckets.")
    print("Payload         Avg chars    Distinct/equal-len    Role bits   Given len")
    for name, stats in result["modes"].items():
        _show_sizes(name, stats, "role_size_bits")
    print(f"\nOriginal table membership on {result['inventory_size']} words ({result['known']} matches)")
    print("Payload         Avg chars    Distinct/equal-len  Member bits")
    for name, stats in result["membership"].items():
        _show_sizes(name, stats, "membership_bits")
    print("See kl3_lab/PRODUCTIVE.md. SIV covers the lemma only.")


def _show_lemma(verb, codec):
    print("Explicit lemma:", verb.base, "(" + verb.kind + ")")
    if codec.profile:
        print("Profile:", codec.profile.id)
        print("Role     English          KL3 form          Stress                 IPA")
        for role, word in verb.forms():
            form = codec.encode_form(verb.base, role)
            reading = codec.profile.read(form)
            print(f"{role:<9}{word:<17}{form:<18}{reading.marked:<23}/{reading.ipa}/")
        return
    print("Role     English          KL3 form    | Automatic reading of English spelling")
    for role, word in verb.forms():
        encoded = codec.encode_form(verb.base, role)
        guess = analyse(word)
        print(f"{role:<9}{word:<17}{encoded:<12} | {guess.lemma} + {guess.role}")


def length_summary(result):
    print("Bare words, including the grammatical marker")
    print("minimum = modeled length before grouping adjacent widths")
    print("Sample        Mode           Mean  Median    Min    Max   In range 6-10")
    for sample, modes in result["lengths"].items():
        for mode, data in modes.items():
            print(f"{sample:<14}{mode:<12}{data['mean']:>7.2f}{data['median']:>8g}"
                  f"{data['min']:>7}{data['max']:>7}   {data['in_range']}/{data['count']}")
    print("\nPairs of equal-length lemmas, averaged over 8 keys")
    print("Matching two root letters given same / different English edge letter")
    for name, stats in result["modes"].items():
        rates = stats["orthography"]["rates"]
        details = [f"{edge} {r['same']:.2%} / {r['different']:.2%}" for edge, r in rates.items()]
        print(f"{name:<12}" + "    ".join(details))
    print("\nUnseen forms, modeled packets")
    print("Payload         Avg chars    Distinct/equal-len    Role bits   Given len")
    _show_sizes("minimum", result["minimum"]["role_sizes"], "role_size_bits")
    for mode, data in result["modes"].items():
        _show_sizes(mode, data["role_sizes"], "role_size_bits")
    print("See kl3_lab/SYLLABIC.md. The syllabic mode provides no authentication.")


def profile_summary(result):
    print("Short phonetic words. All lengths include the final vowel.")
    print("Profile   Clusters   Unique IPA   Mean (280 forms / 10k words / story)")
    for name, stats in result["profiles"].items():
        means = "".join(f"{stats['lengths'][k]['mean']:>11.3f}" for k in ("unseen", "inventory", "story"))
        print(f"{name:<10}{stats['clusters']:>8}{stats['distinct_inventory_ipa']:>13} {means}")
    print("\nUnique profile identifications and empirical information lower bounds")
    print("Words       Spelling    Bits     Spelling + exact stress    Bits")
    channels = result["recognition"]["channels"]
    for n, row in channels["spelling"].items():
        other = channels["stress"][n]
        a = f"{row['unique']}/{row['trials']}"
        b = f"{other['unique']}/{other['trials']}"
        print(f"{n:<6}{a:>14}{row['lower_bound_bits']:>8.3f}{b:>28}{other['lower_bound_bits']:>8.3f}")
    print("Public, balanced demo keys. No speech recognition or key recovery. See talk/README.md.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true", help="Print all observations and statistics as JSON.")
    mode.add_argument("--text", help="Show a bare translation under the public demo key.")
    mode.add_argument("--lemma", help="Generate all four productive forms of one lowercase English lemma.")
    parser.add_argument("--productive", action="store_true", help="Use the new-verb experiment or codec.")
    spelling = parser.add_mutually_exclusive_group()
    spelling.add_argument("--siv", action="store_true", help="Use SIV roots with --lemma or --text.")
    spelling.add_argument("--syllabic", action="store_true",
                          help="Use short syllabic roots or run the word-length study.")
    spelling.add_argument("--phonetic", nargs="?", const="auto",
                          choices=("auto", "initial", "penult", "final", "heavy"),
                          help="Select a sound profile, or run the profile study with --phonetic alone.")
    parser.add_argument("--ask-key", action="store_true", help="Prompt for a passphrase for a phonetic example.")
    parser.add_argument("--wav", type=Path, help="Record a phonetic lemma's four forms to a new WAV file.")
    parser.add_argument("--short", action="store_true", help="Omit the base marker with --text.")
    args = parser.parse_args()
    example = args.lemma is not None or args.text is not None
    if args.short and (args.text is None or args.productive or args.siv or args.syllabic or args.phonetic):
        parser.error("--short requires the original KL3 --text mode")
    if args.siv and not example:
        parser.error("--siv requires --text or --lemma")
    if args.phonetic and args.phonetic != "auto" and not example:
        parser.error("A named profile requires --text or --lemma. The study compares all four profiles.")
    if args.wav and (not args.phonetic or args.lemma is None):
        parser.error("--wav requires --phonetic and --lemma")
    if args.ask_key and not (args.phonetic and example):
        parser.error("--ask-key requires --phonetic and either --text or --lemma")
    if example:
        # Windows pipes can default to an ANSI code page even with Unicode argv.
        if not sys.stdout.isatty() and hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        key = getpass("Lab passphrase: ") if args.ask_key else DEMO_KEY
        if not key.strip():
            parser.error("A non-empty passphrase is required")
        if args.lemma is not None or args.productive or args.siv or args.syllabic or args.phonetic:
            codec = ProductiveKL3(key, siv=args.siv, syllabic=args.syllabic, phonetic=args.phonetic)
        else:
            codec = KL3(key, mark_base=not args.short)
    if args.lemma is not None:
        try:
            verb = paradigm(args.lemma)
        except ValueError as error:
            parser.error(str(error))
        _show_lemma(verb, codec)
        if args.wav:
            from .voice import render_wav
            words = [codec.profile.read(codec.encode_form(verb.base, role)).ipa for role, _ in verb.forms()]
            try:
                audio = render_wav(words)
                with args.wav.open("xb") as stream:
                    stream.write(audio)
            except (OSError, RuntimeError, ValueError) as error:
                parser.error(str(error))
            print("Audio:", args.wav)
    elif args.text is not None:
        body = codec.translate(args.text)
        print("KL3:", body)
        if args.phonetic:
            print("Profile:", codec.profile.id, "(phonetic words only, in KL3 order)")
            for form in body.split():
                if not form.startswith("a"):
                    reading = codec.profile.read(form)
                    print(f"{form:<18}{reading.marked:<23}/{reading.ipa}/")
        print("Recovered:", repr(codec.translate_back(body)))
    else:
        if args.phonetic:
            from .profile_study import run_profiles
            experiment, display = run_profiles, profile_summary
        elif args.syllabic:
            experiment, display = run_lengths, length_summary
        elif args.productive:
            experiment, display = run_productive, productive_summary
        else:
            experiment, display = run, summary
        result = experiment()
        if args.json:
            print(json.dumps(result, indent=2, allow_nan=False))
        else:
            display(result)


if __name__ == "__main__":
    main()

"""Explore KL4 English grammar. Examples use the public key kryptolang-demo."""

import argparse
from dataclasses import asdict
from getpass import getpass
import json
from pathlib import Path
import sys

from kl3_lab.experiment import DEMO_KEY

from .codec import KL4
from .grammar import MODELS, TENSES, NUMBERS


def _example(codec, text):
    body = codec.translate(text)
    restored = codec.translate_back(body)
    if restored != text:
        raise ValueError("Text did not round-trip.")
    return {"grammar": asdict(codec.grammar), "phonetics": codec.profile.id,
            "english": text, "translation": body, "recovered": restored,
            "clauses": [asdict(trace) for trace in codec.explain(text)]}


def _lemma(codec, lemma):
    rows = []
    for tense in TENSES:
        for number in NUMBERS:
            form = codec.encode_verb(lemma, tense, number)
            ipa = " ".join(reading.ipa for reading in codec.pronounce(form))
            rows.append(dict(tense=tense, number=number, kl4=form, ipa=ipa))
    return {"grammar": asdict(codec.grammar), "phonetics": codec.profile.id,
            "lemma": lemma, "stem": codec.stem(lemma), "forms": rows,
            "word_family": codec.family(lemma)}


def _show(row):
    g = row["grammar"]
    print(f"\n{g['model'].upper()}   main {g['order']}   question {g['question_order']}"
          f"   dependent {g['dependent_order']}   sound {row['phonetics']}")
    if "lemma" in row:
        print("Stem:", row["stem"])
        for form in row["forms"]:
            print(f"{form['tense']:<9} {form['number']}   {form['kl4']:<24} /{form['ipa']}/")
        print("Word formation rules (possible spellings, including invented words)")
        for kind, (english, word) in row["word_family"].items():
            print(f"{kind:<13} {english:<20} {word}")
    else:
        print("English:  ", repr(row["english"]))
        print("KL4:      ", row["translation"])
        print("Recovered:", repr(row["recovered"]))
        if not row["clauses"]:
            print("Lexical spelling only. No clause recognised.")
        for trace in row["clauses"]:
            a = trace["analysis"]
            print(f"  {''.join(a['roles'])} -> {trace['target_roles']}    {a['lemma']} / {a['form']}"
                  f" / {a['tense']} / {a['number']}    cue {trace['cue']}")


def _study(report):
    print("Manual English labels    parsed    matched")
    for label, e in report["english"].items():
        print(f"{label:<24}{e['parsed']:>3}/{e['total']}    {e['correct']:>3}/{e['total']}")
    print("\nStory letters per English word, then binary observation successes")
    print("Model               letters    cues     verb        direct cue     KL4 cue")
    for model, result in report["models"].items():
        story = result["story"]
        counts = report["leakage"]["models"][model]
        pairs = [f"{v['correct']}/{v['trials']}" for v in counts.values()]
        print(f"{model:<20}{story['letters_per_source_word']:>6.3f}"
              f"{story['cue_letters']/story['english_words']:>9.3f}     "
              + "".join(f"{p:<14}" for p in pairs))
    for channel, scores in report["leakage"]["model_guess"].items():
        print(f"Grammar from four forms ({channel}): {scores['correct']}/{scores['trials']}")
    print("\nConsistent choices per exercise (rule-based, no human scores)")
    for task, counts in report["compatible_choices"].items():
        print(f"{task:<26} {counts}")


def main():
    if not sys.stdout.isatty() and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_mutually_exclusive_group()
    cmd.add_argument("--text", help="Translate English, show the analysis and check recovery.")
    cmd.add_argument("--read", help="Recover English from a complete KL4 translation.")
    cmd.add_argument("--lemma", help="Show a verb and productive word family, in lowercase.")
    cmd.add_argument("--study", action="store_true", help="Recompute all measurements.")
    cmd.add_argument("--score", type=Path, help="Recalculate scores from an exported exercise JSON.")
    model = parser.add_mutually_exclusive_group()
    model.add_argument("--model", default="auto", choices=("auto", *MODELS))
    model.add_argument("--compare", action="store_true", help="Apply all models to the same input.")
    parser.add_argument("--ask-key", action="store_true", help="Prompt for an experimental passphrase.")
    parser.add_argument("--wav", type=Path, help="Record a translation to a new file (optional eSpeak NG).")
    parser.add_argument("--json", action="store_true", help="Machine-readable output.")
    args = parser.parse_args()
    if args.wav and (args.text is None or args.compare):
        parser.error("--wav requires --text and one model")
    if (args.study or args.score) and (args.ask_key or args.compare or args.model != "auto"):
        parser.error("Study and scores are fixed, independent of the selected key and model.")
    if args.read is not None and args.compare:
        parser.error("Use the sender's model to read a translation.")
    try:
        if args.study:
            from .study import run_study
            result = run_study()
            if not args.json:
                _study(result)
                return
        elif args.score:
            from .lessons import compare_attempt
            result = compare_attempt(json.loads(args.score.read_bytes()))
        else:
            key = getpass("Lab passphrase: ") if args.ask_key else DEMO_KEY
            if args.read is not None:
                result = KL4(key, model=args.model).translate_back(args.read)
                if not args.json:
                    print(result)
                    return
            else:
                rows = []
                for model_name in MODELS if args.compare else (args.model,):
                    codec = KL4(key, model=model_name)
                    text = args.text if args.text is not None else "She walks. They walked. Did they walk?"
                    row = _lemma(codec, args.lemma) if args.lemma is not None else _example(codec, text)
                    if args.wav:
                        from kl3_lab.voice import render_wav
                        audio = render_wav(codec.speech(row["translation"]))
                        with args.wav.open("xb") as stream:
                            stream.write(audio)
                        row["audio"] = str(args.wav)
                    rows.append(row)
                    if not args.json:
                        _show(row)
                if not args.json:
                    return
                result = rows if args.compare else rows[0]
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

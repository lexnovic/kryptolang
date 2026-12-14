# Kryptolang · What does a word reveal?

Can you tell `go go` from `go do` if you cannot read either word? This eight-minute talk uses KL3 to show how repeated words, roots, endings and stress give clues to an observer.

## Present the talk

Extract the full project and open the `talk` folder. Start the [11-slide PowerPoint deck](Kryptolang.pptx) in Presenter View for speaker notes or use the [slide PDF](Kryptolang-slides.pdf). All demonstrations run offline.

| Slides | What to show |
| --- | --- |
| 1–3 | Trace `went` from its lemma `go` to the Syllabic spelling `mofewo`. |
| 4–6 | Open [the two-message experiment](demo.html). Ask the audience to choose between `go go` and `go do`. Compare how three encodings handle the first letter. |
| 7–8 | Compare story word lengths, then the modeled packet sizes for `travel` and `hiking`. |
| 9 | Open [the listening page](listen.html), select `flarn` and press **Play all**. Keep `examples.js` and `audio/` beside the page. The [four readings in one WAV](flarn.wav) also work on their own. |
| 10 | Ask which profiles allow `resobu`. All four do. Add stress as `re-so-BU` and only `final` fits. |
| 11 | Return to [Change a vowel](demo.html). Copy the ending from `did` and watch `go` become `went`. |

The spelling examples on slides 1–8 and 11 use Syllabic. Phonetic uses different alphabets and key derivation labels. Both modes show repetition and accept the marker change. The browser examples are precomputed.

### Reading and print copies

- Read the [report](Report.md), edit the [Word document](Kryptolang.docx) or print the [eight-page PDF](Kryptolang.pdf). All three include the measurement tables and references.
- The [presenter's guide](Defense.md) includes a one-minute demo, a running order and seven questions with answers. The [two-page PDF](Defense.pdf) is sized for printing.
- Inspect the [recorded measurements](results.json) or reproduce them locally.

## Reproduce the results

Use Python 3.10 or later and the [project environment](../README.md#quick-start). Run these commands from the repository root. The demo passphrase `kryptolang-demo` is public.

```sh
python -m kl3_lab.defense
python -m kl3_lab --productive
python -m kl3_lab --syllabic
python -m kl3_lab --phonetic
python -m unittest discover -s tests
```

`kl3_lab.defense` shows both bare translations and then checks a real KL2 packet. The other studies calculate hypothetical sizes for a single word per packet. KL3 has no whole-message encryption API.

To compare a fresh profile study with the published data without overwriting anything, run this Python snippet from the project root.

```python
import json
from pathlib import Path
from kl3_lab.profile_study import run_profiles

saved = json.loads(Path("talk/results.json").read_bytes())
assert run_profiles() == saved
```

If the comparison fails, check the corpus versions and floating-point values. `python -m kl3_lab --phonetic --json` prints all fields.

| JSON field | Meaning |
| --- | --- |
| `english` and `profiles.*.lengths` | English and KL3 lengths in three samples |
| `profiles.*.family` and `profiles.*.role` | True matches, false matches and missed matches between forms |
| `packet`, `padding` and `inventory_padding` in a profile | Modeled sizes and distinguishable pairs. Step 1 leaves the size unchanged. |
| `recognition.keys` and `recognition.batches` | 64 public keys and 170 lemmas divided into ten groups |
| `recognition.channels.spelling` and `recognition.channels.stress` | Written forms alone or written forms with exact stress positions |
| `unique` and `remaining` | Trials with one candidate and the distribution of candidate counts |
| `uniform_guess_success` | Mean probability of success when choosing uniformly among the remaining profiles |
| `lower_bound_bits` and `profile_bits` | A bound based on candidate counts and the empirical mutual information between the true profile and the candidate set |

Slide 10 reports `unique / trials`. The study keeps the first 16 keys that select each profile. Each key uses the same ten batches and overlapping prefixes of 1, 2, 4, 8 and 16 words. These observations are dependent. The program reads exact stress positions from the rules. It does not recognize speech or recover passwords.

## Choose a sound profile

```sh
python -m kl3_lab --phonetic --lemma flarn
python -m kl3_lab --phonetic penult --text "I went. She flarned."
python -m kl3_lab --phonetic --lemma go --ask-key
```

`--phonetic` alone uses `auto` for examples, so the key selects the profile. Specify `initial`, `penult`, `final` or `heavy` to override it. Use a practice passphrase and the same settings on both sides. Punctuation, numbers, mixed case and non-ASCII tokens use a reversible literal spelling without syllable annotations.

```python
from kl3_lab import ProductiveKL3
from kl3_lab.profile_study import compatible

lang = ProductiveKL3("kryptolang-demo", phonetic="auto")
form = lang.translate("go")
assert form == "resobu"
assert lang.translate_back(form) == "go"
reading = lang.profile.read(form)
assert reading.marked == "re-so-BU"
assert len(compatible(form)) == 4
assert compatible(form, reading.stress) == {"final"}
```

## Generate audio

The existing 128 clips need only a browser. Install the optional eSpeak NG package to make your own recordings.

```sh
python -m pip install espeakng-loader==0.2.4
python -m kl3_lab --phonetic heavy --lemma walk --wav walk-heavy.wav
```

`--wav` writes a new file and refuses to replace an existing one. To rebuild the entire listening set, run `python -m kl3_lab.samples`. This replaces `talk/examples.js`, `talk/flarn.wav` and the recordings in `talk/audio/`. The synthesizer reads supplied phonemes. The study did not evaluate naturalness, accent or intelligibility for listeners.

## Code and data

[Pronunciation rules](../kl3_lab/phonetics.py) · [Root numbering](../kl3_lab/syllabic.py) · [Profile study](../kl3_lab/profile_study.py) · [Message experiments](../kl3_lab/defense.py) · [KL2 packets](../kryptolang.py)

[Verb forms](../kl3_lab/REPORT.md) · [New verbs](../kl3_lab/PRODUCTIVE.md) · [Word length](../kl3_lab/SYLLABIC.md) · [Data sources](../data/README.md) · [Held-out forms](../data/kl3_unseen_v1.tsv) · [Story](../kl2-1000-words/original.txt)

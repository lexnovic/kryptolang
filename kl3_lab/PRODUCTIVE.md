# KL3 study 2 · New verbs without a shared word list

If the sender knows that `flarned` means `flarn` in the past tense, the receiver can recover both pieces on first sight. The two sides need the same rules, original KL3 table, mode and key. Neither has to add `flarn` to a dictionary.

An isolated spelling poses a different problem. On 280 previously unseen spellings, the analyzer identified **251 lemma–role pairs** correctly. Both encodings recovered **all 280 original spellings**. The word `axes` shows how both results can be true.

## Try a new verb

Run these commands from the repository root after [setup](../README.md#quick-start). The examples use the public passphrase `kryptolang-demo`.

```sh
python -m kl3_lab --lemma flarn
python -m kl3_lab --lemma axe
python -m kl3_lab --productive --text "I flarned. She is flarning."
python -m kl3_lab --lemma flarn --siv
python -m kl3_lab --productive
python -m kl3_lab --productive --json
```

`--lemma` accepts lowercase letters `a–z`. It generates four spellings and shows how the analyzer would read each one without the lemma. The productive text mode also reorders blocks of tokens.

| Role | English | Compact form |
| --- | --- | --- |
| `base` | flarn | **setuterimi**nu |
| `past` | flarned | **setuterimi**se |
| `ing` | flarning | **setuterimi**ka |
| `third` | flarns | **setuterimi**re |

The endings carry over from the [first study](REPORT.md). The new encoding applies one rule to all roots, including familiar ones. Read earlier translations with the original `KL3` class.

```python
from kl3_lab import ProductiveKL3, analyse, paradigm

sender = ProductiveKL3("kryptolang-demo")
reader = ProductiveKL3("kryptolang-demo")
assert paradigm("flarn").past == "flarned"
form = sender.encode_form("flarn", "past")
assert reader.decode_form(form) == ("flarn", "past")
assert reader.translate_back(form) == "flarned"
assert analyse("flarning") == ("flarn", "ing")

text = "We flarned.  What a day!\r\n"
assert reader.translate_back(sender.translate(text)) == text
```

## Two readings of the same word

Both `ax` and `axe` can produce `axes`. Passing an explicit lemma preserves the distinction.

```python
from kl3_lab import ProductiveKL3

lang = ProductiveKL3("kryptolang-demo")
a = lang.encode_form("ax", "third")
b = lang.encode_form("axe", "third")
assert a != b
assert lang.translate_back(a) == lang.translate_back(b) == "axes"
assert lang.decode_form(b) == ("axe", "third")
assert lang.translate("axes") == a
```

The [analyzer](morphology.py) first checks the 400 familiar forms. For new words it tries stripping endings, restoring a final `e`, changing `i` back to `y` and undoing consonant doubling. It accepts a candidate only if generating the form reproduces the input exactly. Rule order breaks ties. If nothing fits, the word becomes its own base.

The analyzer ignores context and part of speech. It takes `added` to come from `ad` and reads the pronoun `this` as `thi + third`. Mixed case, numbers, punctuation and non-ASCII text use a separate literal spelling. `encode_form` and `decode_form` work on single lowercase forms.

## Evaluation on unseen verbs

The [70 hand-labeled verbs](../data/kl3_unseen_v1.tsv) share no spelling with the [original 400 forms](../data/kl3_verbs_v1.tsv). The [evaluation](generalization.py) reads the held-out file for scoring. A [test](../tests/test_kl3_productive.py) runs a receiver without that file. Invented words follow specified analogies. Regular verbs use American spellings such as `traveled`. This small, deliberately chosen sample tests specific rules.

| Group | Generated from the lemma | Past tense alone | Correct lemma and role from spelling |
| --- | ---: | ---: | ---: |
| 50 regular | 150 / 150 | 50 / 50 | 186 / 200 |
| 10 invented | 30 / 30 | 10 / 10 | 38 / 40 |
| 10 irregular | 20 / 30 | 0 / 10 | 27 / 40 |
| **Total** | **200 / 210** | **60 / 70** | **251 / 280** |

Generation scores the three derived forms. Analysis scores all four spellings independently. The rules missed every unseen irregular past, including `bend → bent`. Each JSON row includes the reference, generated spelling, inferred lemma and role, and both automatic translations.

## What the bare translation reveals

In [both modes](productive.py) the last two letters mark the role. Matching the rest of the word linked **356 of 420 pairs** from the same verb, with no false matches. Analysis errors accounted for the other 64 pairs. Matching the marker linked 9,042 of the 9,660 pairs with the same role and incorrectly linked 682 pairs with different roles.

- **Compact** maps each lemma letter to a fixed syllable. Repeated letters and shared spellings are easy to spot.
- **SIV** pads the lemma with zero bytes to a multiple of eight, then uses the [AES-SIV codec](../spelling.py) with a separate derived key. Identical lemmas still yield identical roots. The comparison skips the fixed `ia` prefix.

Take one explicit base for each of the 170 lemmas. Among 4,093 equal-length pairs, 259 share the first English letter. How often does a matching first syllable predict this?

| Mode | True matches | False matches | Missed matches |
| --- | ---: | ---: | ---: |
| Compact | 259 | 0 | 0 |
| SIV | 10 | 113 | 249 |

This comparison tests one feature under one public key. **SIV authenticates only the lemma.** Replacing one valid marker with another can change the decoded form. Word order and literal tokens are also outside that protection.

## What packet size reveals

Use the [KL2 size model](REPORT.md#what-packet-length-reveals) with one equally weighted word per packet. The `padded` control adds zero bytes to Compact before the hypothetical outer encryption. Round the lemma length up to a multiple of eight letters, allow two bytes per letter and add two for the role. This changes only the modeled size.

| Payload | Mean characters | Distinguishable pairs of 6,761 | Role bits | Extra role bits given length |
| --- | ---: | ---: | ---: | ---: |
| Original UTF-8 | 50.01 | 0 | 0.4985 | 0 |
| Compact | 56.98 | 4,334 | 0.0101 | 0.8852 |
| Padded | 66 | 0 | 0 | 0 |
| SIV | 151 | 0 | 0 | 0 |

`travel` and `hiking` each have six letters. Their inferred lemmas have six and four. Compact would give packets of 60 and 55 characters, enough to distinguish these two candidates.

All inferred lemmas here have two to seven letters, so the last two rows each have a constant size. Repeat the test on the [10,000-word inventory](../data/vocabulary_en_v1.txt), where longer lemmas occur and 377 spellings belong to the original table.

| Payload | Mean characters | Membership bits | Distinguishable pairs of 6,140,705 |
| --- | ---: | ---: | ---: |
| Original KL3 fixed | 69.19 | 0.23165 | 2,266,266 |
| Compact | 61.11 | 0.03774 | 3,440,201 |
| Padded | 69.60 | 0.01043 | 374,619 |
| SIV | 156.99 | 0.01043 | 374,619 |

Padding and SIV produced the same size measurements for membership and distinguishable pairs. Padding cost fewer characters. SIV also weakened the first-letter signal in the bare translation. Both left measurable length differences in the mixed inventory.

[Next study · Short syllabic words](SYLLABIC.md)

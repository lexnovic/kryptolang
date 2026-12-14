# KL3 study 1 · What verb forms and packet lengths reveal

With the demo key, `went` becomes `leruse` and `sang` becomes `telase`. The last syllable links the two past forms. The first two syllables of `leruse` link it to `go`. A reader can spot both relationships without knowing any English translations.

Giving every form a six-letter spelling hides the difference between forms from an observer who sees **only packet length**. Mix in other words and the same length reveals which words belong to the verb table.

## Reproduce the study

Follow the [setup instructions](../README.md#quick-start), then run these commands from the repository root with the environment active.

```sh
python -m kl3_lab
python -m kl3_lab --text "I went home. She goes home."
python -m kl3_lab --text "go" --short
python -m kl3_lab --json
python -m unittest discover -s tests -p "test_kl3_experiment.py"
```

The first command prints a summary. The JSON contains 400 observations in `rows`, aggregate results in `modes`, a vocabulary comparison in `control` and six complete examples in `sentences`. The demo passphrase is `kryptolang-demo`.

KL3 produces bare, unauthenticated translations. The [experiment](experiment.py) **models** packet lengths using KL2 framing. KL3 has no encrypted packet format or HTTP endpoint.

## Reading the bare translation

The [v1 table](../data/kl3_verbs_v1.tsv) contains 50 regular and 50 irregular English verbs. Each row gives the base, simple past, `-ing` form and third-person singular present. All 400 spellings are distinct. The hand-built table uses `burned` and `dreamed` and excludes verbs such as `cut` whose forms would repeat across columns.

The [codec](language.py) uses separate HMAC labels for two keyed permutations. One assigns a unique two-syllable root to each verb from a pool of 1,024. The other chooses four shared markers from 32 syllables. In `fixed` mode every form has a marker. In `short` mode the base has none. Bold letters show the roots in `fixed` mode.

| Lemma | Base | Past | -ing | Third person |
| --- | --- | --- | --- | --- |
| go | **leru**nu | **leru**se | **leru**ka | **leru**re |
| sing | **tela**nu | **tela**se | **tela**ka | **tela**re |
| play | **sali**nu | **sali**se | **sali**ka | **sali**re |

```python
from kl3_lab import KL3

language = KL3("kryptolang-demo")  # Use mark_base=False for short mode.
assert language.translate("went") == "leruse"
assert language.translate_back("leruse") == "went"
message = "We sang.  The café was full!\r\n"
assert language.translate_back(language.translate(message)) == message
```

Both participants need the same passphrase, table and `mark_base` setting. The codec reorders blocks of tokens and preserves capitalization. It uses a separate spelling prefixed with `a` for unknown words, mixed case, punctuation and explicit whitespace. It reads `saw` as a form of `see` even in `a saw`. The original spelling still survives.

### Can a reader group the forms without the key?

There are 79,800 unordered pairs of different rows. Matching first two syllables predict a shared lemma. Matching last syllables in KL2 or matching markers after the root in KL3 predict a shared role. The empty marker in `short` counts as a value. The table supplies the correct labels.

| Prediction | Encoding | True matches | False matches | Missed matches |
| --- | --- | ---: | ---: | ---: |
| Same lemma | KL2 | 537 | 742 | 63 |
| Same lemma | Both KL3 modes | 600 | 0 | 0 |
| Same role | KL2 | 11,930 | 729 | 7,870 |
| Same role | Both KL3 modes | 19,800 | 0 | 0 |

For base–past pairs, KL2 linked 31 of 50 irregular verbs and KL3 linked all 50. Both linked all 50 regular verbs. KL3 assigns roots using the very table being scored. These perfect matches say little about [unseen verbs](PRODUCTIVE.md). Equality alone also leaves the actual English lemma and role unnamed.

## What packet length reveals

Each equally weighted word forms one message. Add 12 bytes for a nonce and 16 for a tag to the payload, encode as unpadded Base64 and add four characters for `kl2.`. For a payload of `B` bytes, the resulting size is `4 + ceil(4 × (B + 28) / 3)`. A [regression test](../tests/test_kl3_experiment.py) checks this formula against real KL2 packets for all 400 forms.

| Payload | Mean characters | Distinguishable pairs of 14,594 | Role bits | Extra role bits given length |
| --- | ---: | ---: | ---: | ---: |
| Original UTF-8 | 49.03 | 0 | 0.4943 | 0 |
| KL2 | 61.60 | 5,036 | 0.1436 | 0.6907 |
| KL3 short | 49.25 | 4,521 | 0.8113 | 0.5977 |
| KL3 fixed | 50.00 | 0 | 0 | 0 |

- **Distinguishable pairs** count two possible English words of the same length whose packets differ in size. An observer who knows both candidates can then tell which was sent. The count measures comparisons between candidates.
- **Role bits** measure empirical mutual information `I(F; S)` between role `F` and packet size `S`. The four equally frequent roles start with two bits of uncertainty.
- **Extra role bits given length** measure `I(F; S | L) = I(F; (L, S)) − I(F; L)` for English length `L`. For raw UTF-8, the English length already accounts for all the information in packet size.

In `short` mode the base takes 47 characters and the other forms take 50. Marking the base costs 0.75 characters on average and removes this difference. The zero in the last row applies only to this feature, sample and observation.

## What changes in a mixed vocabulary?

Of the [10,000 English entries](../data/vocabulary_en_v1.txt), 377 occur in the verb table. Their `fixed` translations take six bytes. Every other entry takes `1 + 3k` bytes for an integer `k`. A 50-character packet therefore identifies a table member exactly. Membership starts with only 0.231646 bits of uncertainty because members are rare.

The padding control adds zero bytes to the translation up to the next multiple of the indicated step. Aligned lengths stay unchanged. Bare translations contain no zero bytes, so removing this padding is unambiguous.

| Payload | Mean characters | Distinguishable pairs of 6,140,705 | Membership bits |
| --- | ---: | ---: | ---: |
| Original UTF-8 | 50.90 | 0 | 0.016884 |
| KL2 | 68.66 | 2,013,002 | 0.030800 |
| KL2 letter by letter | 69.71 | 0 | 0.016884 |
| KL3 fixed | 69.19 | 2,266,266 | 0.231646 |
| Fixed, 8-byte step | 73.60 | 1,570,931 | 0.191402 |
| Fixed, 16-byte step | 78.15 | 799,985 | 0.060248 |
| Fixed, 32-byte step | 86.65 | 23,135 | 0.003533 |
| Fixed, 64-byte step | 127.00 | 0 | 0 |

A spelling control finds 989 pairs where adding `ed` or `ing` to at least two letters gives another entry. Both KL2 and letter-by-letter spelling preserve the full prefix in all 989 pairs. Even `not → noted` qualifies, so this test alone cannot establish grammatical kinship.

## Why whole sentences change the result

`walk` and `hike` both have four letters. Only `walk` occurs in the KL3 table. Each cell gives modeled packet sizes in characters, first for `walk` and then for `hike`. The examples deliberately straddle padding boundaries.

| Sentence | No padding | 16 bytes | 32 bytes | 64 bytes |
| --- | ---: | ---: | ---: | ---: |
| We … . | 67 / 76 | 84 / 84 | 84 / 84 | 127 / 127 |
| We … together. | 102 / 111 | 106 / 127 | 127 / 127 | 127 / 127 |
| They … every Sunday. | 124 / 134 | 127 / 148 | 127 / 170 | 127 / 212 |

The last two translations take 62 and 69 bytes. A 64-byte step puts one in a single block and the other in two. The step that equalized every isolated word leaves a visible difference here. An independent sentence corpus would let us measure how often this happens and separate the effects of word count and table membership.

[Metrics](metrics.py) · [Data sources](../data/README.md) · [Next study · New verbs](PRODUCTIVE.md)

# KL3 study 3 · Short words with shared roots

Can a word stay short, keep its family resemblance and give away less about the spelling of unrelated roots? In the [1,000-word English story](../kl2-1000-words/original.txt), Syllabic averaged **7.70 letters per word**. **958 words** fell within the target of 6–10 letters.

## Try Syllabic

After [setup](../README.md#quick-start), run these commands from the repository root.

```sh
python -m kl3_lab --syllabic --lemma flarn
python -m kl3_lab --syllabic --text "I flarned. She is flarning."
python -m kl3_lab --syllabic
python -m kl3_lab --syllabic --json
```

The last two commands reproduce the study. In the JSON, `lengths` describes word lengths, `modes` contains comparisons by encoding and key, and `minimum` gives the control without grouping adjacent lengths.

With `kryptolang-demo`, only the last vowel changes across the four forms.

| Lemma | Base | Past | -ing | Third person |
| --- | --- | --- | --- | --- |
| flarn | **zelehuc**e | **zelehuc**o | **zelehuc**u | **zelehuc**a |
| go | **mofew**e | **mofew**o | **mofew**u | **mofew**a |
| sing | **wehawop**e | **wehawop**o | **wehawop**u | **wehawop**a |

```python
from kl3_lab import ProductiveKL3

sender = ProductiveKL3("kryptolang-demo", syllabic=True)
reader = ProductiveKL3("kryptolang-demo", syllabic=True)
form = sender.encode_form("flarn", "past")
assert form == "zelehuco"
assert reader.decode_form(form) == ("flarn", "past")
assert reader.translate_back(form) == "flarned"

message = "We flarned.  Then we sang!\r\n"
assert reader.translate_back(sender.translate(message)) == message
```

Both sides need the same mode, passphrase and [table of familiar verbs and exceptions](../data/kl3_verbs_v1.tsv). New lemmas require no updates to the table. [Compact and SIV](PRODUCTIVE.md) remain available.

## Word lengths

Means include the grammatical ending and exclude spaces, punctuation and packet framing. Repeated words count each time they appear in the story. A separate round-trip check covers the entire story, including its layout.

| Sample | English | Compact | SIV | Syllabic | Syllabic at 6–10 letters | Longest in Syllabic |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Held-out forms](../data/kl3_unseen_v1.tsv) | 6.28 | 11.45 | 82.00 | **8.21** | 280 / 280 | 10 |
| [Inventory](../data/vocabulary_en_v1.txt) | 6.93 | 14.58 | 86.45 | **9.98** | 7,296 / 10,000 | 19 |
| [Story](../kl2-1000-words/original.txt) | 4.36 | 10.19 | 82.68 | **7.70** | 958 / 1,000 | 17 |

These samples informed the choice of length groups. Results on other texts depend on the distribution of lemma lengths. Mixed case, numbers and non-ASCII tokens still use a separate literal spelling.

## How a lemma becomes a root

1. The [analyzer](morphology.py) selects a lemma and role. Use `encode_form` to specify an ambiguous reading yourself.
2. The [root encoder](syllabic.py) assigns a unique number to each lowercase ASCII lemma. Letters have values 1 through 26, so leading `a` characters survive.
3. An experimental eight-round Feistel network with HMAC-SHA-256 permutes the numbers within a square subset of the available range. Decoding reverses the rounds.
4. The number selects a root that starts with a consonant. Each following group contains a vowel and one or two consonants. One of four key-selected vowels marks the role at the end of the word.

There are 19 initial consonants, 95 two-letter groups and 1,140 three-letter groups. The number of possible tails of length `n` follows `T(n) = 95 T(n−2) + 1140 T(n−3)`, with `T(0) = 1`, `T(1) = 0` and `T(2) = 95`. Counting the options lets the encoder select a root without storing a list of words. Lemmas longer than 64 letters use blocks of up to 64 separated by `a`. Repeated full blocks remain recognizable.

## What remains visible

With automatic analysis, all three modes recovered 280 of 280 spellings. Root equality revealed 356 of 420 pairs from the same verb and linked no unrelated verbs. The 64 misses came from [ambiguous or incorrect analyses](PRODUCTIVE.md#two-readings-of-the-same-word).

For a second test, take one explicit base for each of 170 lemmas and compare the 4,093 equal-length pairs. Look for agreement in the first two or last two letters of the encoded roots, excluding the role marker and the fixed SIV prefix. The table gives average match rates over eight fixed demo keys.

| Root letters compared | Corresponding English letter matches | English letter differs |
| --- | ---: | ---: |
| Compact, first two | 100% | 0% |
| Syllabic, first two | 0.92% | 1.15% |
| Compact, last two | 100% | 0% |
| Syllabic, last two | 0.47% | 0.36% |

Compact makes the English first letter predictable from a matching first syllable. In Syllabic, the root prefixes matched about as often whether the English initials agreed or differed. This comparison tests just two spelling features.

## Why group lengths?

Lemmas with 1–3, 4–5 and 6–7 letters produce words of 6, 8 and 10 letters respectively. Longer lemmas use the smallest width that accommodates their entire length class. The `minimum` control keeps the same analysis and skips grouping adjacent classes.

| Measurement | Minimum width | Syllabic |
| --- | ---: | ---: |
| Mean letters in the story | 7.35 | 7.70 |
| Mean letters in the 10,000-word inventory | 9.63 | 9.98 |
| Distinguishable pairs among 6,761 equal-length pairs | 4,312 | 2,489 |
| Extra role information given English length | 0.869 bits | 0.429 bits |

The last two rows use the [KL2 size model](REPORT.md#what-packet-length-reveals) with one held-out form per packet. An observer can distinguish two candidate words of equal English length when the packet sizes differ. Grouping added about 0.35 letters per story word and reduced the count of distinguishable pairs on the held-out forms by 42%.

**Limits.** Repetition, shared roots, grammatical markers and some length information remain visible. Another valid marker can replace the original. Syllabic offers no authentication or guarantee of confidentiality. Similar word lengths imply nothing about cryptographic strength. Whether people can pronounce the words easily remains an open question.

[Measurements](lengths.py) · [Round-trip tests](../tests/test_kl3_syllabic.py) · [Metric tests](../tests/test_kl3_lengths.py) · [Next study · Sound profiles](../talk/README.md)

# Kryptolang

Kryptolang is an experimental keyed language. Its default format, **kl2**, has an open vocabulary. Two installations with the same passphrase can read a new word on its first appearance, including in their first message. Both work offline using rules shipped with the program.

The passphrase determines an ordered alphabet of 256 three-letter syllables and separate syllables for the English spelling endings `-ed` and `-ing`. Each byte of a stem's UTF-8 spelling selects one syllable directly. A reader looks up each syllable's byte and restores the exact spelling. ASCII capitals use the uppercase form of the matching syllable. The same byte rule covers invented words, Unicode, punctuation and whitespace.

The ending rule applies to ASCII alphabetic words with at least two letters before a lowercase or uppercase ending. For example, the public demo key gives `flarn` the form `ituoriuluitoomu`, `flarned` adds `iri`, and `flarning` adds `opi`. This rule describes literal spelling. Irregular pairs such as `go` and `went` each retain their own spelling.

The grammar reorders blocks of tokens. A bare translation exposes recurring stems and endings. For private transport, a kl2 packet encrypts and authenticates the complete translation with AES-256-GCM, using a fresh 96-bit nonce and a separate key derived from the passphrase. The packet carries its version and sealed content. A receiver can read packets in any delivery order.

## Run the demo

Use Python 3.10 or later. Open Windows PowerShell in the repository directory and run the demo.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe demo.py --text "I see fire. Я вижу огонь!"
```

On macOS or Linux, create the environment with `python3 -m venv .venv` and use `.venv/bin/python` for the remaining commands. The demo prints sample dictionary entries, the generated word-order rules and a complete translation. It uses a public example passphrase. Supply `--ask-key` to enter your own passphrase at a hidden prompt.

## KL4 English grammar lab

The [KL4 guide (Russian)](kl4_lab/README.md) covers key-selected syntax, three ways to express tense and number, reversible word families and [measured information leakage](kl4_lab/results.json). The open translation exposes structure and preserves punctuation and spacing. It provides no confidentiality or authentication. KL2 remains the default packet format.

Open [the comparison](kl4_lab/index.html) or [the 18-question self-test](kl4_lab/learn.html) from a local checkout. The pages run offline with their neighbouring JavaScript and audio files.

```powershell
.\.venv\Scripts\python.exe -m kl4_lab --compare --text "She walked. They walked. They walk."
.\.venv\Scripts\python.exe -m kl4_lab --lemma teach
.\.venv\Scripts\python.exe -m kl4_lab --study
```

## KL3 morphology lab

The [offline experiment and results (Russian)](kl3_lab/REPORT.md) compare KL2 with two reversible encodings of [100 English verbs](data/kl3_verbs_v1.tsv). Try the public demo key with the following commands.

```powershell
.\.venv\Scripts\python.exe -m kl3_lab
.\.venv\Scripts\python.exe -m kl3_lab --text "I went home. She goes home."
.\.venv\Scripts\python.exe -m kl3_lab --json
```

KL3 exposes shared roots and grammatical markers by design. The lab models packet lengths using KL2 framing. It has no packet API. Existing KL1 and KL2 formats and HTTP defaults remain unchanged.

### New verbs

The [second study (Russian)](kl3_lab/PRODUCTIVE.md) separates generation from an explicit lemma, inference from an isolated spelling, and exact recovery of text. The 70 [evaluation verbs](data/kl3_unseen_v1.tsv) are used only for scoring. Try any lowercase English or invented lemma.

```powershell
.\.venv\Scripts\python.exe -m kl3_lab --lemma flarn
.\.venv\Scripts\python.exe -m kl3_lab --productive --text "I flarned. She is flarning."
.\.venv\Scripts\python.exe -m kl3_lab --productive
.\.venv\Scripts\python.exe -m kl3_lab --productive --json
```

Add `--siv` to `--lemma` or `--text` to compare deterministic AES-SIV roots with compact syllabic roots. This lab uses a public demo key. Even with a private key, the grammatical markers and message order remain unauthenticated.

### Short syllabic words

The [third study (Russian)](kl3_lab/SYLLABIC.md) measures word length and spelling similarities. In this opt-in mode each root encodes the whole lemma and a single final vowel marks its grammatical role. No new vocabulary file is needed to translate. Repeated roots and word lengths remain visible. This experimental spelling provides no authentication.

```powershell
.\.venv\Scripts\python.exe -m kl3_lab --syllabic --lemma flarn
.\.venv\Scripts\python.exe -m kl3_lab --syllabic --text "I flarned. She is flarning."
.\.venv\Scripts\python.exe -m kl3_lab --syllabic
.\.venv\Scripts\python.exe -m kl3_lab --syllabic --json
```

### Sound profiles and the cryptography talk

The [Russian talk and reproduction guide](talk/README.md) includes an editable report, slides with speaker notes, two offline demonstrations and [measured results](talk/results.json). The fourth study tests whether public spelling rules and exact stress positions reveal which of four profiles was selected by a key. The sound profiles retain the short syllabic word lengths. They provide no message authentication.

```powershell
.\.venv\Scripts\python.exe -m kl3_lab.defense
.\.venv\Scripts\python.exe -m kl3_lab --phonetic --lemma flarn
.\.venv\Scripts\python.exe -m kl3_lab --phonetic heavy --text "I flarned."
.\.venv\Scripts\python.exe -m kl3_lab --phonetic --json
```

The [listening page](talk/listen.html) uses local recordings. Generating new WAV files requires the optional voice dependency described in the guide.

## Translate a message

```python
from kryptolang import Kryptolang

key = "kryptolang-demo"
sender = Kryptolang(key)
receiver = Kryptolang(key)

text = "Rain!  Дождь!\r\n"
body = sender.translate(text)
assert receiver.translate_back(body) == text
forms = sender.build_lexicon(text)

packet = sender.encrypt(text)
assert Kryptolang(key).decrypt(packet) == text
assert receiver.recover_lexicon(packet) == forms
```

## HTTP API

Start the local server with `python app.py` using the project environment. It listens at `http://127.0.0.1:5000`. Both endpoints accept JSON. Invalid requests return HTTP 400 with an `error` field.

| Request | JSON fields | Response |
| --- | --- | --- |
| `POST /lexicon` | `passphrase`, `text` | `format` and the `lexicon` used in that text |
| `POST /process` | `operation: "translate"` or `"translate_back"`, `passphrase`, `text` | `result` containing the bare translation or its original text |
| `POST /process` | `operation: "encrypt"`, `passphrase`, `text` | `result` containing a sealed kl2 packet |
| `POST /process` | `operation: "decrypt"`, `passphrase`, `text` containing the packet | `result` containing the original text |

The following commands send a message from a second PowerShell window and read it back.

```powershell
$uri = "http://127.0.0.1:5000/process"
$body = @{ operation = "encrypt"; passphrase = "kryptolang-demo"; text = "I flarn. Yesterday I flarned. Now I am flarning." }
$packet = (Invoke-RestMethod -Uri $uri -Method Post -ContentType "application/json" -Body ($body | ConvertTo-Json)).result
$body = @{ operation = "decrypt"; passphrase = "kryptolang-demo"; text = $packet }
(Invoke-RestMethod -Uri $uri -Method Post -ContentType "application/json" -Body ($body | ConvertTo-Json)).result
```

## Reading earlier formats

The version prefix selects the reader when decrypting a packet. To produce kl1 translations or read bare kl1 text, explicitly pass a vocabulary size to the Python constructor, HTTP request or demo. For example, run `python demo.py --size 100`. A request to `POST /lexicon` with a passphrase and an explicit size returns the complete kl1 profile. A kl1 packet exposes its translated body and authenticates it with HMAC-SHA-256.

| kl1 vocabulary size | Included English entries |
| --- | --- |
| 100 | English glosses of Swadesh's 100-concept list from 1955. |
| 215 | English glosses of the separate 1950 concept list published in *Salish Internal Relationships*. |
| 1,000 or 10,000 | Entries from both historical lists, expanded with frequent forms from an English-language book corpus. |

Swadesh's 1950 article gives the figure 225 for the initial list, enumerates 215 concepts and uses 165 in the Salish comparison. Kryptolang uses the 215 enumerated concepts for the historical profile. The 100- and 215-entry profiles follow different lists. [1950 article](https://doi.org/10.1086/464084) · [Concepticon's 215-item list](https://concepticon.clld.org/contributions/Swadesh-1950-215) · [Vocabulary sources and attribution](data/README.md)

## Tests and earlier prototype

Run `python -m unittest discover -s tests -v` with the project environment. The original 14-word prototype and its eight validation examples are available separately with `python legacy_kryptolang.py`. Its grammar can change the English tense during decoding. Its output uses a distinct legacy format.

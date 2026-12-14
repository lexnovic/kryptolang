# Kryptolang

Kryptolang turns text into a made-up language and recovers the original spelling, punctuation and whitespace. Two people with the same passphrase and rules can exchange a word they have never seen before. Everything runs locally.

With the public demo passphrase `kryptolang-demo`, the default **KL2** language spells `flarn` as `ituoriuluitoomu`. Add `-ed` and the translation gains `iri`. The **KL3** lab goes a step further. It gives `go` and `went` the same root. The **KL4** lab uses the surrounding sentence to decide which verb form to write.

| To try this | Start here |
| --- | --- |
| Translate text or exchange authenticated packets | [KL2 quick start](#quick-start) · [Python](#python-api) · [HTTP](#local-http-api) |
| Explore verb forms, word length and pronunciation | [KL3 experiments](#kl3-verb-forms-and-sound) |
| Compare three grammars or try 18 exercises | [KL4 guide](kl4_lab/README.md) |
| Present the experiments or reproduce the figures | [Talk and demos](talk/README.md) · [Slides](talk/Kryptolang-slides.pdf) · [Report](talk/Report.md) |
| Read older messages or rebuild the vocabulary | [KL1 compatibility](#earlier-formats) · [Data and attribution](data/README.md) |

**What stays visible?** Anyone looking at a bare translation can see patterns such as repeated words. Only `Kryptolang.encrypt` in the default KL2 mode encrypts and authenticates the whole translation. Packet length remains visible. The labs use public examples and provide no message authentication.

## Quick start

Use Python 3.10 or later. Run the commands from the repository root. After installation, the demo, labs and tests work offline.

```sh
git clone https://github.com/lexnovic/kryptolang.git
cd kryptolang
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo.py --text "I flarn. Yesterday I flarned. Now I am flarning."
```

**macOS or Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python demo.py --text "I flarn. Yesterday I flarned. Now I am flarning."
```

The demo prints the token dictionary, word order, translation and packet. It then verifies both round trips. The translation repeats across runs with the same key. The packet changes each time. Use `--ask-key` for a hidden passphrase prompt.

In the rest of the guides, `python` means the interpreter in this environment. Activate it with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash, or keep using the full interpreter path above.

### Try it without Python

Download or clone the whole project, extract it if necessary and open one of these files in a browser. Keep the JavaScript and audio files beside the pages. GitHub displays the HTML source.

- [Spot a repeated word](talk/demo.html) and see what happens when you change a vowel.
- [Listen to four sound profiles](talk/listen.html) for eight verbs in four forms.
- [Compare three grammars](kl4_lab/index.html) on 14 English examples.
- [Take the 18-question self-test](kl4_lab/learn.html) and save your answers locally.

## Python API

```python
from kryptolang import Kryptolang

key = "kryptolang-demo"  # Public example
sender = Kryptolang(key)
reader = Kryptolang(key)

text = "Rain!  A café in the rain.\r\n"
body = sender.translate(text)
assert reader.translate_back(body) == text
assert sender.translate("flarned") == "ituoriuluitoomuiri"

packet = sender.encrypt(text)
assert packet.startswith("kl2.")
assert reader.decrypt(packet) == text
assert reader.recover_lexicon(packet) == sender.build_lexicon(text)
```

`build_lexicon(text)` returns one entry per distinct token, including punctuation and explicit whitespace. `recover_lexicon(packet)` reconstructs those entries after checking the packet. Neither participant needs earlier messages.

### How KL2 works

1. [Split the text](language_rules.py) into words, punctuation and whitespace. Adjacent words imply one ordinary space. Other spacing gets its own tokens.
2. [Encode each token](open_vocabulary.py) using a keyed alphabet of 256 three-letter syllables, one per UTF-8 byte. ASCII capitals use uppercase syllables. In ASCII words, the endings `ed`, `ing`, `ED` and `ING` each take one syllable if at least two letters remain. This is a spelling rule. `go` and `went` keep separate spellings.
3. Rotate each block of tokens and optionally reverse it according to the key. `translate_back` undoes the ordering and spelling rules.
4. For a [KL2 packet](kryptolang.py), `encrypt` uses a separate derived key, a fresh random 12-byte nonce and AES-256-GCM. The `kl2.` prefix precedes the unpadded URL-safe Base64 encoding of the nonce, ciphertext and 16-byte tag. The version is authenticated as associated data.

A wrong key or a damaged packet raises `ValueError`. Packets can arrive in any order. The reader keeps no replay history and will accept the same valid packet again. The project uses a fixed scrypt salt so installations can reproduce the same language. Treat this as an experimental implementation and keep real secrets out of the demos.

## Local HTTP API

Run `python app.py` to start the Flask development server at `http://127.0.0.1:5000`. Keep it local. Requests include the passphrase in plain JSON. Send a JSON object with `Content-Type: application/json` and a nonblank string `passphrase`. Validation errors return HTTP 400 with an `error` field.

| POST endpoint | Other fields | Response |
| --- | --- | --- |
| `/process` | `operation` set to `translate`, `translate_back`, `encrypt` or `decrypt` and a string `text` | `result` with the requested translation, packet or original text |
| `/lexicon` | `text` and optionally `vocabulary_size` | `format` and `lexicon` for the supplied text |
| `/lexicon` | `vocabulary_size` alone | `vocabulary_size` and the complete KL1 `lexicon` |

Use `translate_back` for a bare translation and `decrypt` for a packet. Supply the entire input in `text`. Omit `vocabulary_size` when decrypting because the packet identifies its own format.

In a second PowerShell window, send a message and read it back.

```powershell
$uri = "http://127.0.0.1:5000/process"
$body = @{ operation = "encrypt"; passphrase = "kryptolang-demo"; text = "I flarned." }
$packet = (Invoke-RestMethod -Uri $uri -Method Post -ContentType "application/json" -Body ($body | ConvertTo-Json)).result
$body = @{ operation = "decrypt"; passphrase = "kryptolang-demo"; text = $packet }
(Invoke-RestMethod -Uri $uri -Method Post -ContentType "application/json" -Body ($body | ConvertTo-Json)).result
```

## KL3 verb forms and sound

The [first study](kl3_lab/REPORT.md) compares KL2 with two encodings of [100 English verbs](data/kl3_verbs_v1.tsv). The [second](kl3_lab/PRODUCTIVE.md) separates generating a form from guessing its lemma. The [third](kl3_lab/SYLLABIC.md) measures word length and spelling similarity. The [fourth](talk/Report.md) asks how much a written word and its stress reveal about a sound profile.

```sh
python -m kl3_lab --text "I went home. She goes home."
python -m kl3_lab --lemma flarn
python -m kl3_lab --productive --text "She flarned."
python -m kl3_lab --syllabic --lemma flarn
python -m kl3_lab --phonetic heavy --lemma walk
python -m kl3_lab.defense
```

Use `python -m kl3_lab` alone for the first study. Add `--productive`, `--syllabic` or `--phonetic` for the others. Each study accepts `--json`. KL3 models packet sizes using KL2 overhead. It has no packet API.

## KL4 English grammar

[KL4](kl4_lab/README.md) can mark tense and number with two endings, one combined ending or separate words. Compare the same sentence under each model, inspect a word family or reproduce the [published measurements](kl4_lab/results.json).

```sh
python -m kl4_lab --compare --text "She walked. They walked. They walk."
python -m kl4_lab --lemma teach
python -m kl4_lab --study
```

KL3 and KL4 run separately from the HTTP server. Both labs include optional [speech synthesis](talk/README.md#generate-audio). The bundled recordings work without extra packages.

## Earlier formats

To write KL1 or read a bare KL1 translation, set `vocabulary_size` in the Python constructor or JSON request, or run `python demo.py --size 100`. A KL1 packet exposes the translated body and authenticates it with HMAC-SHA-256. The default reader can decrypt both KL1 and KL2 packets.

| KL1 size | Inventory |
| ---: | --- |
| 100 | Swadesh’s 1955 core list |
| 215 | The separate 1950 list in its historical order |
| 1,000 or 10,000 | Both lists expanded with frequent forms from English-language books |

See [data sources and licensing](data/README.md) for the differences between the historical lists. The original 14-word prototype has a separate format. Run `python legacy_kryptolang.py` for its eight examples. Its grammar can change the tense during decoding.

## Tests

```sh
python -m unittest discover -s tests -v
```

The [tests](tests/) cover the codecs, HTTP API, experimental measurements and offline exercises. The repository includes an [Apache 2.0 license](LICENSE). The [data guide](data/README.md) records third-party attribution and the steps to rebuild the English inventories.

# Kryptolang · What does a word reveal?

Can a language make related words easy for a learner to recognize while hiding the same relationship from an observer? Kryptolang lets us test what a keyed spelling reveals and what someone can still learn when only the size of an encrypted packet is visible.

> Consider two messages of equal length, **go go** and **go do**. To distinguish their bare KL3 translations, compare the two words within the message. This works under every key.

### The question

A useful feature of a reversible language is the ability to read an unfamiliar word on first sight. The sender and reader share the rules and a passphrase. They can use a new verb immediately, without agreeing on a translation first. The regular patterns that make this possible are visible to other readers too.

We test three properties separately. **Reversibility** means recovering the exact input string. **Confidentiality** concerns what others can learn about its content. **Integrity** requires detecting unauthorized changes.

### What the observer receives

| Experiment | Available evidence | Question |
| --- | --- | --- |
| Bare KL3 | Words, boundaries and rules | Which roots and endings recur? |
| Editing KL3 | A word and a known marker | Will the reader accept a change? |
| Packet length | Size and two candidate words | Can we rule out one candidate? |
| Pronunciation | Spelling with or without stress | Which profile did the key select? |

The algorithms are public. The key stays fixed within each trial. The observer's decision rule has no access to it. We publish the practice keys for reproducibility. The examples below use `kryptolang-demo`.

**KL3** is the language lab. **KL2** has a separate operation that encrypts and authenticates a complete translation. For KL3 we calculate what a packet would cost with the same overhead. The project implements no encrypted KL3 packet format.

## How a key turns a lemma into a word

The analyzer assigns each English verb a dictionary form, or lemma, and one of four roles. It reads `went` as `go + past`. A sender can also specify the pair explicitly. In Syllabic mode the lemma determines the root and the role determines its final vowel.

| English | Lemma | Role | Root | Marker | KL3 spelling |
| --- | --- | --- | --- | --- | --- |
| go | go | base | mofew | e | mofewe |
| went | go | past | mofew | o | mofewo |
| going | go | ing | mofew | u | mofewu |
| goes | go | third | mofew | a | mofewa |

### Numbering and permuting the roots

Give letters a through z values 1 through 26. Start at zero, read left to right and update x ← 26x + the letter value. Subtract one at the end. For `go` this gives 7 × 26 + 15 − 1 = **196**. This numbering preserves leading letters a.

Lemmas with one to three letters occupy 26 + 26² + 26³ = **18,278** ranks. A five-letter root of the form CVCVC, where C is a consonant and V a vowel, allows 19 × 95² = 171,475 spellings. The permutation uses a square of 414² = 171,396 positions. Adding the role marker makes a six-letter word.

Write each rank as two digits a and b in base r. Eight Feistel rounds permute the digits. Each round function F uses HMAC-SHA-256 [2] with the key, root width, round number and right digit.

> A forward round gives (u, v) = (b, (a + F(b)) mod r). Its inverse is (a, b) = ((v − F(u)) mod r, u). Run the inverse rounds in reverse order to recover the input.

With the demo key, `go` maps to rank **108,974** and root `mofew`. The lab derives 32 bytes from the passphrase with scrypt, using N = 32,768, r = 8 and p = 1 [3]. A fixed salt lets separate installations reproduce the same language.

The inverse explains why the spelling is reversible. The security of this custom construction remains unproven. NIST SP 800-38G specifies separate format-preserving encryption algorithms [4].

## Two tests for the bare translation

### Which message did the sender choose?

The sender flips a fair coin to pick `go go` or `go do`. Both inputs take five bytes and both Syllabic translations take thirteen. The observer receives one translation and must name the original message.

| Input | Example translation | Decision rule |
| --- | --- | --- |
| go go | mofewe mofewe | The two words match |
| go do | mofewe gihame | The two words differ |

A fixed key always gives the same spelling for the same form. The distinct lemmas `go` and `do` have different ranks, so a reversible permutation must give them different roots. Reordering the words preserves equality. The observer therefore succeeds with probability 1. Random guessing succeeds with probability ½.

> The gain in success probability is **1 − ½ = ½**. Before seeing the translation the observer faces one bit of uncertainty. After the comparison, zero bits remain [1]. The observer never has to translate an individual word.

### Will the reader accept a change in meaning?

Suppose the observer knows that `did` translates to `gihamo` and that the final `o` marks the past. Replacing the `e` of `mofewe` with `o` gives a valid form, `mofewo`. The reader recovers `went` in place of `go`. A spelling check accepts both words. Copying that marker requires no key.

### A control with a real KL2 packet

By default, `Kryptolang.encrypt` seals the complete KL2 translation with AES-256-GCM. It uses a separate key, a random 12-byte nonce, the version as associated data and a 16-byte authentication tag. GCM requires nonce uniqueness under each key [5].

The command `python -m kl3_lab.defense` encrypts `go go` twice. In the control run, the two packets differed and each took 59 characters. Both decoded correctly. Changing one ciphertext bit caused authentication to fail. The reader keeps no record of earlier packets, so replaying a valid packet still works.

## What survives in a shorter word?

The study uses four forms of each of 70 verbs outside the original table, the 10,000-word project inventory and a 1,000-word English story. Repeated words count each time in the story. Letter counts include grammatical endings and exclude spaces, punctuation and packet framing.

| Sample | English | Compact | Syllabic | Phonetic | SIV |
| --- | --- | --- | --- | --- | --- |
| 280 forms | 6.28 | 11.45 | 8.21 | 8.21 | 82.00 |
| 10,000 words | 6.93 | 14.58 | 9.98 | 9.98 | 86.45 |
| Story | 4.364 | 10.192 | 7.697 | 7.697 | 82.676 |

Syllabic added **3.333 letters per story word**, a **76.4%** increase over English. It used 24.5% fewer letters than Compact. Of 1,000 words, 958 fell between 6 and 10 letters. These samples informed the choice of length groups.

### Recovering a spelling and identifying its lemma

All four sound profiles recovered every held-out spelling, each inventory entry and the full story. The analyzer identified both lemma and role correctly in **251 of 280** cases. For instance, `ax` and `axe` can both produce `axes`. An unexpected choice of lemma can still give the right spelling.

Four forms of a verb make six unordered pairs. That gives 70 × 6 = 420 related pairs. Matching roots linked **356 of 420**, missed 64 and never linked two different verbs in this sample. An observer can recover much of the family structure without knowing any translations.

### What changes when we permute an entire lemma?

Among 170 distinct lemmas, 4,093 pairs had the same English length. We averaged the results over eight keys. When the English first letters matched, the first two letters of the Compact roots matched 100% of the time. When the initials differed, the rate was 0%. Compact assigns a fixed syllable to each letter. In Syllabic, the corresponding rates were **0.92% and 1.15%**. This comparison tests one specific feature.

For comparison, SIV applies deterministic authenticated encryption to a padded lemma [6]. Spelling the encrypted bytes as syllables contributes to its length. The role marker and word order remain outside that protection.

## What can packet size reveal?

The observer knows two possible English words of the same length and sees only the packet's character count. If the sizes differ, that count identifies the chosen word. Holding the English length constant isolates the effect of translation.

### From a translation to a packet size

Let B be the number of bytes after any padding. The KL2 model adds a 12-byte nonce and a 16-byte tag [5]. The program uses unpadded Base64 and the four-character prefix `kl2.`. The ceiling brackets mean round up to the nearest integer.

> S = 4 + ⌈4 × (12 + B + 16) / 3⌉. Both `travel` and `hiking` have six letters. Syllabic gives `gutfudinze` and `bomwakhu`. Without extra padding, their modeled packets take 55 and 52 characters.

There are 6,761 unordered pairs of equal English length among the 280 forms. Using the smallest widths with at least five letters per root separated 4,312 pairs. Grouping adjacent lemma lengths reduced that to **2,489 pairs (36.81%)**. In the story the cost was about 0.35 extra letters per word.

Let F be the role and L the English length. How much does seeing S reduce uncertainty about F once L is known? The conditional mutual information H(F | L) − H(F | L, S) fell from **0.869 to 0.429 bits** [1]. Each of the 280 observations has equal weight.

### What does padding buy?

Add zero bytes up to the next multiple of a chosen step. Leave aligned lengths unchanged. Repeat the comparison on the inventory, where 6,140,705 pairs have equal English length. Each size below is a mean in characters. The pair counts show how often the sizes differ.

| Step | 280 forms, size | Pairs of 6,761 | Inventory, size | Pairs of 6,140,705 |
| --- | --- | --- | --- | --- |
| None | 52.41 | 2,489 | 54.90 | 2,556,311 |
| 8 bytes | 54.28 | 1,719 | 58.69 | 1,426,475 |
| 10 bytes | 55.00 | 0 | 58.52 | 781,712 |
| 16 bytes | 63.00 | 0 | 63.47 | 8,581 |

Every held-out translation has 6–10 letters. A 10-byte step equalizes their lengths. The inventory includes words up to 19 letters, so the same step leaves **12.73%** of its pairs distinguishable. A 20-byte step gives all inventory words a 68-character packet. Whole sentences cross different boundaries. These figures apply to one word per packet.

## Why add pronunciation rules?

Four sound profiles govern the allowed consonants, consonant clusters, readings of certain letters and position of stress. When the key selects the profile, can someone learn a property of that key just by reading the words?

### One word in four profiles

Here we select each profile manually with the same demo key. Capital letters mark the stressed syllable. The decoder receives plain letters without hyphens or stress marks.

| Profile | flarn | Omitted | Clusters | Stressed syllable |
| --- | --- | --- | --- | --- |
| initial | LUN-tef-lo | x | 157 | First |
| penult | cer-VIX-ko | w | 158 | Second to last |
| final | fe-ve-te-MU | j | 157 | Last |
| heavy | QO-di-fy-go | h | 152 | Last closed syllable* |

*If every syllable is open, the heavy profile stresses the first one.*

A syllable is CV or CVC. The final syllable is always open. The rules exclude doubled consonants across syllable boundaries and selected clusters. Each profile allows 19 of the 20 possible initial consonants. Roots may contain six vowels. Four of the five vowels a, e, i, o and u mark the roles at the end of a word.

### Why the lengths stay the same

After the first consonant, the root consists of VC or VCC groups. Let p count allowed pairs of adjacent consonants and T(n) count possible tails of length n. The first group gives either 6 × 19 or 6 × p options.

> T(0) = 1, T(1) = 0 and T(2) = 114. For n ≥ 3, T(n) = 114 T(n − 2) + 6p T(n − 3). The number of roots of width w is 19 T(w − 1).

This is enough to keep the Syllabic length groups. The program checks capacity for every block length from 1 to 64 letters. In each profile the 10,000 inventory words yielded 10,000 distinct phonetic transcriptions. The page `listen.html` offers 128 synthesized examples. Whether people can hear those differences requires a separate study.

## How much does stress reveal?

In automatic mode the top two bits of a separately labeled HMAC-SHA-256 output select one profile P for a key K. We collect 16 demo keys per profile, sort 170 lemmas by SHA-256 and divide them into ten disjoint batches of 17. Every key uses the same batches.

Take the first 1, 2, 4, 8 or 16 base forms in each batch. The last lemma stays unused. For each word, keep the profiles that allow its letters and consonant clusters. The second test also supplies the exact stress position. Intersect the candidate sets across words. The observer never sees the English originals.

> All four profiles allow `resobu`. The reading `re-so-BU` stresses the last syllable. Since the word has no closed syllables, only **final** fits.

| Words | Spelling alone | Share | With exact stress | Share |
| --- | --- | --- | --- | --- |
| 1 | 56 / 640 | 8.75% | 446 / 640 | 69.69% |
| 2 | 135 / 640 | 21.09% | 565 / 640 | 88.28% |
| 4 | 301 / 640 | 47.03% | 622 / 640 | 97.19% |
| 8 | 534 / 640 | 83.44% | 637 / 640 | 99.53% |
| 16 | 632 / 640 | 98.75% | 640 / 640 | 100% |

The table counts trials with exactly one candidate. After 16 spellings without stress, eight trials still have two candidates. Guessing between them adds four correct answers on average, for an expected success rate of **99.375%**.

### What two bits mean

The key determines the profile, so I(K, P) = H(P) ≤ 2 bits. In this balanced sample H(P) = 2. Let C be the remaining set of profiles. Since C always contains the correct one, H(P | C) cannot exceed the mean of log₂ |C| [1]. This gives the bound I(P, C) ≥ 2 − E[log₂ |C|] for the sample.

For one word the lower bound is **0.507 bits** from spelling and **1.697 bits** with stress. Two bits limit the information in the profile label alone. The text may reveal other properties of the key. Reusing keys and batches makes the 640 observations dependent.

## Conclusions and limits

> Repetition distinguishes messages. Roots link related forms. Stress helps identify a property of the key. The same patterns that help someone learn a language can also help an observer.

### Implications for design

**Language.** Permuting whole lemmas preserved shared roots and weakened the first-letter signal. Compact numbering and a one-vowel marker shortened words compared with the Compact encoding. A public pronunciation setting chosen independently of the secret key removes the link between the key and that setting.

**Private messages.** Bare KL3 exposes repetition and accepts changes to endings. A private message needs authenticated encryption over the entire translation [5]. Packet length still deserves separate consideration. Neither the number of rounds nor the length of a derived key establishes security on its own. Passphrase strength also matters.

**Further work.** Measure whole sentences on a fresh corpus. Test how errors in stress annotation affect profile recognition. A listening study could evaluate intelligibility. These experiments used formal rules and exact stress positions. They did not evaluate naturalness or resistance to key recovery.

### Reproduce the measurements

From the repository root, run `python -m kl3_lab.defense` for the demonstration, `python -m kl3_lab --syllabic` for lengths and `python -m kl3_lab --phonetic --json` for the full profile study. See `data/` for the inputs, `talk/results.json` for the measurements and `talk/README.md` for setup.

### References and standards

[1] C. E. Shannon. [Communication Theory of Secrecy Systems](https://doi.org/10.1002/j.1538-7305.1949.tb00928.x). Bell System Technical Journal, 28(4), 1949, pp. 656–715. Message and key uncertainty.

[2] H. Krawczyk, M. Bellare and R. Canetti. [RFC 2104, section 2](https://www.rfc-editor.org/rfc/rfc2104.html#section-2). Definition of HMAC, 1997.

[3] C. Percival and S. Josefsson. [RFC 7914, sections 2 and 6](https://www.rfc-editor.org/rfc/rfc7914.html#section-6). The scrypt key derivation function, 2016.

[4] M. Dworkin. [NIST SP 800-38G](https://doi.org/10.6028/NIST.SP.800-38G). Methods for format-preserving encryption, 2016.

[5] D. McGrew. [RFC 5116, sections 5.1 and 5.2](https://www.rfc-editor.org/rfc/rfc5116.html#section-5.2). Authenticated encryption and AES-GCM parameters, 2008.

[6] D. Harkins. [RFC 5297, section 4](https://www.rfc-editor.org/rfc/rfc5297.html#section-4). Deterministic authenticated encryption with AES-SIV, 2008.

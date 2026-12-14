# English vocabulary and evaluation data

The default [KL2 language](../README.md#how-kl2-works) spells tokens directly. The files here supply the older KL1 profiles and the KL3 and KL4 experiments.

## Lab datasets

| File | Rows | Purpose |
| --- | ---: | --- |
| [kl3_verbs_v1.tsv](kl3_verbs_v1.tsv) | 100 | Four distinct forms per verb, with 50 regular and 50 irregular verbs. The KL3 reader uses this table. |
| [kl3_unseen_v1.tsv](kl3_unseen_v1.tsv) | 70 | Held-out forms for 50 regular, 10 invented and 10 irregular verbs. None of the 280 spellings occur in the first table. |
| [kl4_clauses_v1.tsv](kl4_clauses_v1.tsv) | 56 | Hand-labeled development examples for the English clause parser. |
| [kl4_unseen_clauses_v1.tsv](kl4_unseen_clauses_v1.tsv) | 24 | A separate set labeled before the follow-up evaluation. |

The KL3 columns are `base`, `past`, `ing`, `third` and `kind`. The [new-verb study](../kl3_lab/PRODUCTIVE.md) scores generation and analysis separately. The held-out table is unnecessary for translating messages.

The KL4 tables pair each `sentence` with the main verb's `lemma` and surface `form`, the clause's `tense`, the subject's `number` (`sg` or `pl`) and a `question` flag (0 or 1). The [evaluation](../kl4_lab/evaluation.py) requires all five labels to match and supplies the question mark to the parser. The labels treat `you` as singular and `every morning` or `every evening` as habitual present.

The [1,000-word story](../kl2-1000-words/original.txt) provides continuous text for both labs. The studies count repeated words each time they appear. They also check recovery of the complete text, including punctuation and whitespace.

## KL1 vocabulary profiles

| Profile size | Inventory | Order |
| --- | --- | --- |
| 100 | Swadesh’s 1955 core | First 100 lines of `vocabulary_en_v1.txt`, in Concepticon’s order |
| 215 | Complete 1950 historical list | All data rows in `swadesh_1950_215.tsv`, in source order |
| 1,000 / 10,000 | Both historical lists, expanded with English word-frequency data | First 1,000 / 10,000 lines of `vocabulary_en_v1.txt` |

The English inventories are public. The key assigns artificial forms to them. The 215-entry historical list has its own order. Its first five entries are *I, thou, he, we, ye*. The 100-entry list begins with *all, ashes, bark, belly, big*.

## Historical sources and token choices

Morris Swadesh’s 1950 paper *Salish Internal Relationships* proposes the earlier inventory. Concepticon counts 215 listed entries and notes that the paper gives the number as 225. The TSV preserves the Concepticon item ID, concept ID, concept gloss, number and English gloss for each entry, and adds a separate `headword` column for the encoder. [Original paper](https://doi.org/10.1086/464084) · [Concepticon 1950 inventory](https://concepticon.clld.org/contributions/Swadesh-1950-215)

The 1955 core retains 92 historical items and adds eight items marked with an asterisk in Concepticon’s 1955 data. The two files share 90 exact Concepticon IDs because the alignment uses broader concepts for *meat (flesh)* and *warm (hot)* in 1955. Their Kryptolang vocabularies share 91 literal headwords because of the singular-pronoun spelling choice described below. [Concepticon 1955 inventory](https://concepticon.clld.org/contributions/Swadesh-1955-100)

The encoder matches literal spellings. Contextual meanings remain available in the source glosses. Every headword is a single lowercase ASCII word. We remove source asterisks and explanatory parentheses and use these conventions.

| Source forms | Encoder convention |
| --- | --- |
| 1950 *thou*, *ye* | Keep `thou` and `ye` as distinct forms for the singular and plural pronouns. |
| 1955 *thou* | Use the modern spelling `you` in the 100-word profile. |
| 1950 *left hand*, *right hand*, *right (correct)* | Use `left`, `right` and `correct` respectively. The original meanings and distinctions remain in the TSV. |
| 1950 parenthetical glosses | Use the leading word, e.g. `brother` for *brother (elder)*, `hit` for *hit (with fist)* and `road` for *road (trail)*. |

Both lists use Concepticon 3.5.0, edited by Johann Mattis List, Annika Tjuka, Frederic Blum, Alžběta Kučerová, Carlos Barrientos Ugarte, Mira Ahmedović, Christoph Rzymski, Simon J. Greenhill and Robert Forkel. The data are licensed under Creative Commons Attribution 4.0 International. [License](https://creativecommons.org/licenses/by/4.0/)

## Expanded vocabulary

The ranked file starts with the 100 headwords from 1955. Lines 101–224 add the 124 spellings unique to the 1950 profile in their historical order. The remaining lines use word counts published by brekker23 in *English-word-frequencies*, from English-language Project Gutenberg books. The dataset is distributed under Apache License 2.0, included in the repository root. Kryptolang keeps ASCII alphabetic forms, combines counts across capitalizations, sorts by decreasing count and then alphabetically for ties, and skips spellings already included. The extensions contain surface forms, including inflections and some names. Their ranking reflects the books in this particular corpus. [Frequency data](https://github.com/brekker23/English-word-frequencies/tree/815665f95ddab30520dff6df260ed3b6244b9638) · [License](../LICENSE)

## Reproducing the inventories

Download the three source files below. The builder works offline with those files and checks their SHA-256 digests.

- [Swadesh-1950-215.tsv](https://raw.githubusercontent.com/concepticon/concepticon-data/83c7da0d9c34c72ff4db75a1080a3b456f539466/concepticondata/conceptlists/Swadesh-1950-215.tsv)
- [Swadesh-1955-100.tsv](https://raw.githubusercontent.com/concepticon/concepticon-data/83c7da0d9c34c72ff4db75a1080a3b456f539466/concepticondata/conceptlists/Swadesh-1955-100.tsv)
- [word_count.txt](https://raw.githubusercontent.com/brekker23/English-word-frequencies/815665f95ddab30520dff6df260ed3b6244b9638/word_count.txt)

```sh
python data/build_vocabulary.py Swadesh-1950-215.tsv Swadesh-1955-100.tsv word_count.txt rebuilt/
```

| Generated file, UTF-8/ASCII with LF line endings | SHA-256 |
| --- | --- |
| `swadesh_1950_215.tsv` | `78bc0fcaab4d82b410b1df16ee6268bc0dcb6832dc6fe53d462ec5e5d2fe144c` |
| `vocabulary_en_v1.txt` | `da3b6875cd00fb009e4d551148b1d7f6083462d91a73e6fa0ecd525b6745d785` |

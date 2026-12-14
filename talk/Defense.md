# KL3 · Presenter's guide

**The main point.** A shared root helps a learner recognize related words. An observer can use the same clue. The experiments measure what spelling, packet length and stress reveal.

## One-minute demonstration

Open [the two-message experiment](demo.html) in a browser or run `python -m kl3_lab.defense` from the repository root. The command also shows how KL2 handles a modified packet.

For a live demonstration, run the Python lines below in order. The key is public. Slide 4 uses Syllabic (`mofewe`). Here we use Phonetic (`resobu`). The repetition test works in both.

```python
from kl3_lab import ProductiveKL3
k = ProductiveKL3("kryptolang-demo", phonetic="auto")
print(k.translate("go go"))                  # resobu resobu
print(k.translate("go do"))                  # resobu nokewu
print(k.profile.read("resobu").marked)       # re-so-BU
did = k.translate("did")
print(did)                                   # nokewo
edited = k.translate("go")[:-1] + did[-1]
print(edited, k.translate_back(edited))      # resobo went
```

**Pause after the first two outputs.** Ask the audience how to tell the messages apart without the key. Their lengths match. Compare the two words within each message. For these two equally likely choices, this reveals one bit and always identifies the answer.

**Show stress and then change the ending.** All four profiles allow `resobu`. Stress on the last syllable leaves only `final`. Now copy the last `o` from the known translation of `did` into `resobu`. The reader gets `went`. Knowing a suitable ending is enough to make this change.

## Seven questions from the audience

**Does the text reveal only two bits?** In `auto` mode the key selects one of four profiles. Learning the profile reveals at most two bits about the key, with the maximum at equal probabilities. That profile applies to the whole text. Repetition, lengths, roots and endings remain visible separately. On 280 held-out forms, root equality exposed 356 of 420 related pairs. The study did not measure total leakage about the text.

**Why is the expected success rate higher than 632 out of 640?** Given 16 words without stress, 632 trials leave one candidate and eight leave two. Guessing between the last two gives four more correct answers on average. The unique share is **98.75%**. Expected success is **636/640 = 99.375%**. With exact stress all 640 trials have one answer.

**How can spelling alone still give 2.00 bits?** In this sample, every observed candidate set corresponded to one true profile, even when two profiles fit the rules. Empirical mutual information therefore reached two bits. The more conservative bound based on the number of candidates is `2 − 8/640 = 1.9875` bits. New data may break the association.

**Why does a short word like go take six letters?** One group covers all 18,278 lemmas of one to three letters. In Phonetic, two open syllables with a fixed final marker would allow only 19 × 6 × 19 = 2,166 roots. This design uses six letters. In the 1,000-word story the mean rose from 4.364 to 7.697 letters (+76.4%). Of those words, 958 had 6–10 letters. Counts include repeats and exclude packet framing.

**What stays visible after encryption?** In the KL2 size model the observer knows two English candidates of equal length. Sending one word at a time gives different packet sizes for 2,489 of 6,761 pairs. Whole sentences need their own measurement.

**How far can we generalize?** The profile study uses 64 keys, 16 per profile. Each key uses the same ten word groups, so the 640 observations are dependent. The program knows the exact stress position from the rules. Human listeners may hear something different.

**Can I trust bare KL3 with a secret?** The two-message example exposes repetition and the vowel edit changes the meaning. Exact recovery under honest delivery establishes reversibility. Private messages need authenticated encryption covering the full message.

## Eight-minute running order

| Time | Slides | What to do |
| --- | --- | --- |
| 0–2 min | 1–3 | Introduce the question and the observer. Trace the word `went`. |
| 2–4 min | 4–6 | Ask the audience to distinguish the two messages. Show shared roots and the effect of permuting a whole lemma. |
| 4–6 min | 7–8 | Explain the 76.4% increase and distinguish word length from packet size using `travel` and `hiking`. |
| 6–8 min | 9–11 | Play `flarn.wav`. Compare 56 with 446 trials. Change one vowel and explain why the full message needs protection. |

[Results](results.json) · [Study method](../kl3_lab/profile_study.py) · [Translation code](../kl3_lab/productive.py)

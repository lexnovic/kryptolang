"""Manual check of the KL4 clause parser on two hand-labelled sets.

The form belongs to the lexical verb, tense to the whole clause and number to
the subject. Singular "you" and habitual present for "every morning/evening"
are the intended readings. The punctuation supplies the question flag.
"""

import csv
import json
from pathlib import Path

from . import english


_DATA = Path(__file__).resolve().parents[1] / "data" / "kl4_clauses_v1.tsv"
_NEW = _DATA.with_name("kl4_unseen_clauses_v1.tsv")
_FIELDS = ("lemma", "form", "tense", "number", "question")


def evaluate(path=_DATA) -> dict:
    """Count complete five-field matches. A null result denotes a refusal."""
    total = parsed = correct = 0
    misses = []
    with path.open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream, delimiter="\t")
        if rows.fieldnames != ["sentence", *_FIELDS]:
            raise ValueError("Unexpected KL4 clause header.")
        for row in rows:
            total += 1
            sentence = row.pop("sentence")
            row["question"] = {"0": False, "1": True}[row["question"]]
            clause = english.parse_clause(sentence[:-1].split(), question=sentence.endswith("?"))
            actual = None
            if clause is not None:
                parsed += 1
                actual = {field: getattr(clause, field) for field in _FIELDS}
            if actual == row:
                correct += 1
            else:
                misses.append({"sentence": sentence, "expected": row, "actual": actual})
    return {"total": total, "parsed": parsed, "correct": correct, "misses": misses}


if __name__ == "__main__":
    print(json.dumps({"development": evaluate(), "new": evaluate(_NEW)}, ensure_ascii=False, indent=2))

import csv
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from kl4_lab import english
from kl4_lab.evaluation import evaluate


DATA = Path(__file__).resolve().parents[1] / "data" / "kl4_clauses_v1.tsv"
FIELDS = ("lemma", "form", "tense", "number", "question")


class ClauseEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with DATA.open(encoding="utf-8", newline="") as stream:
            cls.rows = list(csv.DictReader(stream, delimiter="\t"))

    def test_v1_is_fixed_and_has_unique_sentences(self):
        # Freeze the hand annotations independently of future parser changes.
        data = DATA.read_text(encoding="utf-8").strip().encode("utf-8")
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "6d896b59b3f5d1395142ba2a1ab76bdbde91309142ed5887f6d275f4d315e976")
        self.assertEqual(len(self.rows), 56)
        self.assertEqual(len({r["sentence"].lower() for r in self.rows}), 56)

    def test_format_and_label_coverage(self):
        word = r"[A-Za-z]+(?:['’][A-Za-z]+)?"
        for row in self.rows:
            with self.subTest(sentence=row["sentence"]):
                self.assertEqual(tuple(row), ("sentence", *FIELDS))
                self.assertRegex(row["sentence"], rf"^{word}(?: {word})+[.?!]$")
                self.assertNotRegex(row["sentence"].lower(), r"\b(?:and|but|or|because|while|if)\b")
                self.assertRegex(row["lemma"], r"^[a-z]+$")
                self.assertEqual(row["question"], "1" if row["sentence"].endswith("?") else "0")
        for field, labels in (
            ("form", {"base", "past", "third", "ing", "participle"}),
            ("tense", {"past", "present", "future"}),
            ("number", {"sg", "pl"}),
            ("question", {"0", "1"}),
        ):
            self.assertEqual({row[field] for row in self.rows}, labels)

    def test_counts_require_all_five_matches(self):
        replies = []
        for i, row in enumerate(self.rows):
            fields = {k: row[k] for k in FIELDS}
            fields["question"] = fields["question"] == "1"
            if i < len(FIELDS):
                field = FIELDS[i]
                fields[field] = True if field == "question" else "unexpected"
            replies.append(english.Clause(roles=(), **fields))
        replies[-1] = None
        with patch.object(english, "parse_clause", side_effect=replies) as parser:
            result = evaluate()
        self.assertEqual(parser.call_count, 56)
        for call, row in zip(parser.call_args_list, self.rows, strict=True):
            sentence = row["sentence"]
            self.assertEqual(call.args, (sentence[:-1].split(),))
            self.assertEqual(call.kwargs, {"question": sentence.endswith("?")})
        self.assertEqual((result["total"], result["parsed"], result["correct"]), (56, 55, 50))
        self.assertEqual(len(result["misses"]), 6)
        self.assertIsNone(result["misses"][-1]["actual"])

    def test_real_parser_report_is_consistent_and_json_serializable(self):
        result = evaluate()
        self.assertEqual(set(result), {"total", "parsed", "correct", "misses"})
        self.assertEqual(json.loads(json.dumps(result)), result)
        self.assertEqual(result["total"], len(self.rows))
        self.assertEqual(result["correct"], result["total"] - len(result["misses"]))
        refusals = sum(m["actual"] is None for m in result["misses"])
        self.assertEqual(result["parsed"], result["total"] - refusals)
        for miss in result["misses"]:
            self.assertEqual(set(miss["expected"]), set(FIELDS))
            self.assertNotEqual(miss["actual"], miss["expected"])


if __name__ == "__main__":
    unittest.main()

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from kl4_lab import MODELS
from kl4_lab.evaluation import evaluate, _NEW
from kl4_lab.examples import examples
from kl4_lab.lessons import compare_attempt, exercises, read_lessons, score_attempt
from kl4_lab.study import leakage, lesson_constraints


ROOT = Path(__file__).resolve().parents[1]


class StudyTests(unittest.TestCase):
    def test_interactive_examples_match_the_codec(self):
        js = (ROOT / "kl4_lab" / "examples.js").read_text(encoding="utf-8")
        generated = examples()
        self.assertEqual(json.loads(js.removeprefix("window.KL4_EXAMPLES = ").strip().removesuffix(";")),
                         generated)
        for item in generated["items"]:
            for model in MODELS:
                row = item["models"][model]
                self.assertEqual(row["restored"], item["english"])
                self.assertTrue(row["clauses"])

    def test_new_panel_fixed_before_scoring(self):
        data = _NEW.read_text(encoding="utf-8").strip()
        self.assertEqual(hashlib.sha256(data.encode()).hexdigest(),
                         "dd30343f250d27c8e9dc121381711fe48ba07ee326d27a47eb5c18b09d7333a5")
        rows = list(csv.DictReader(data.splitlines(), delimiter="\t"))
        self.assertEqual(len({r["lemma"] for r in rows}), 24)
        stored = json.loads((ROOT / "kl4_lab" / "results.json").read_bytes())
        self.assertEqual(stored["english"]["new"], evaluate(_NEW))
        self.assertEqual(stored["english"]["development"], evaluate())

    def test_public_observer_and_direct_cue_control(self):
        results = leakage(1)
        self.assertCountEqual(results["keys"].values(), MODELS)
        self.assertEqual(results["model_guess"]["spelling"]["correct"], 3)
        self.assertEqual(results["model_guess"]["joined_control"]["correct"], 2)
        for model, report in results["models"].items():
            self.assertEqual(report["verb"]["trials"], 24)
            self.assertEqual(report["verb"]["correct"], 12 if model == "fusional" else 24)
            self.assertEqual(report["direct_cue"]["bits"], 1)
            self.assertEqual(report["cue"]["bits"], 0)
        with self.assertRaises(ValueError):
            leakage(0)

    def test_bundled_lesson_data_and_choices(self):
        data = read_lessons()
        self.assertEqual(exercises(), data)
        rows = data["rounds"]
        self.assertEqual(len({row["id"] for row in rows}), 18)
        self.assertEqual(sorted(Counter(row["answer"] for row in rows).values()), [4, 4, 5, 5])
        for row in rows:
            column = "kl4" if row["task"] == "form" else "english"
            self.assertTrue(set(row["choices"]).isdisjoint(r[column] for r in row["examples"]))
        for task, counts in lesson_constraints().items():
            self.assertEqual(counts, [4, 4, 4] if task == "fusional/form" else [1, 1, 1])

    def test_score_recomputes_correctness_and_rejects_bad_exports(self):
        rows = read_lessons()["rounds"]
        export = {"version": 1, "lessonVersion": 1, "correct": 0, "responses": [
            {"id": row["id"], "choice": row["answer"], "correct": False, "durationMs": 300}
            for row in rows]}
        scores = score_attempt(export)
        self.assertEqual(scores["overall"], {"total": 18, "correct": 18, "median_ms": 300})
        self.assertEqual(scores["analytic/sentence"]["total"], 3)
        contrast = compare_attempt(export)["by_model"]["fusional"]
        self.assertEqual(contrast["form"]["correct"], 3)
        self.assertEqual(contrast["binary_observer"]["bits"], 0)
        export["responses"][0]["choice"] = 4
        with self.assertRaises(ValueError):
            score_attempt(export)
        export["responses"].pop()
        with self.assertRaises(ValueError):
            score_attempt(export)

    def test_cli_selects_model_and_decodes_without_local_state(self):
        def cli(*args):
            return json.loads(subprocess.check_output(
                [sys.executable, "-B", "-m", "kl4_lab", "--json", *args], cwd=ROOT))
        text = "Did they walk?"
        rows = cli("--compare", "--text", text)
        self.assertEqual([r["grammar"]["model"] for r in rows], list(MODELS))
        self.assertEqual(cli("--model", "analytic", "--read", rows[2]["translation"]), text)
        self.assertEqual(cli("--lemma", "teach")["word_family"]["agent"][0], "teacher")


if __name__ == "__main__":
    unittest.main()

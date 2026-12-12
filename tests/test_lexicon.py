import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from legacy_kryptolang import Kryptolang


ROOT = Path(__file__).resolve().parents[1]


class LexiconTests(unittest.TestCase):
    def test_colliding_roots_are_resolved(self):
        language = Kryptolang("13")
        self.assertNotEqual(language.lexicon["I"], language.lexicon["sun"])
        self.assertEqual(len(language.lexicon), len(set(language.lexicon.values())))

    def test_independent_processes_share_the_dictionary(self):
        program = (
            "import json; from legacy_kryptolang import Kryptolang; "
            "print(json.dumps(Kryptolang('demo').lexicon, sort_keys=True))"
        )
        for seed in ("1", "2"):
            with self.subTest(seed=seed):
                result = subprocess.check_output(
                    [sys.executable, "-c", program],
                    cwd=ROOT,
                    env={**os.environ, "PYTHONHASHSEED": seed},
                    text=True,
                )
                self.assertEqual(json.loads(result), Kryptolang("demo").lexicon)

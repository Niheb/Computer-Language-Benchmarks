import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import compare_results


class CompareResultsTest(unittest.TestCase):
    def test_compare_detects_regression(self):
        old = {"versions": ["c"], "timings": {"c": {"fasta": [1.0, 1.0, 1.0]}},
               "rss_kb": {"c": {"fasta": [1000, 1000, 1000]}},
               "means": {"timings": {"c": {"fasta": 1.0}}, "rss_mib": {"c": {"fasta": 0.976}}}}
        new = {"versions": ["c"], "timings": {"c": {"fasta": [1.2, 1.2, 1.2]}},
               "rss_kb": {"c": {"fasta": [1000, 1000, 1000]}},
               "means": {"timings": {"c": {"fasta": 1.2}}, "rss_mib": {"c": {"fasta": 0.976}}}}
        rows = compare_results.compare(old, new, "timings", 5.0)
        self.assertEqual(rows[0]["status"], "regression")
        self.assertGreater(rows[0]["pct"], 19)


if __name__ == "__main__":
    unittest.main()

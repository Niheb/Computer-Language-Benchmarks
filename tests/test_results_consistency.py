import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT / "scripts"))


class ResultsConsistencyTest(unittest.TestCase):
    def test_goose_outputs_identical(self):
        ov = json.loads((ROOT / "data" / "output_verification.json").read_text())
        for bench, vs in ov.items():
            self.assertEqual(vs["goose"]["status"], "ok")
            self.assertEqual(vs["goose_opt"]["status"], "ok")
            self.assertEqual(vs["goose"]["sha256"], vs["goose_opt"]["sha256"])

    def test_matrix_covers_goose_variants(self):
        m = json.loads((ROOT / "data" / "optimization_matrix.json").read_text())
        for bench, per in m.items():
            self.assertIn("goose", per)
            self.assertIn("goose_opt", per)

    def test_significance_bootstrap_range(self):
        import significance
        lo, hi = significance.boot_ratio([1.0, 1.1, 0.9], [0.5, 0.6, 0.55])
        self.assertGreater(lo, 1.0)
        self.assertGreater(hi, lo)

    def test_scaling_includes_goose_variants(self):
        sc = json.loads((ROOT / "data" / "scaling_results.json").read_text())
        self.assertIn("goose", sc["variants"])
        self.assertIn("goose_opt", sc["variants"])
        for bench, data in sc["benchmarks"].items():
            for pt in data["points"]:
                self.assertIn("goose", pt["timings"])
                self.assertIn("goose_opt", pt["timings"])

    def test_goose_compiler_comparison(self):
        d = json.loads((ROOT / "data" / "goose_compiler_comparison.json").read_text())
        for v in ("goose", "goose_opt_gcc", "goose_opt"):
            self.assertIn(v, d["means"]["timings"])
            self.assertTrue(d["means"]["timings"][v])
        for b in ("binarytrees", "fasta", "pidigits"):
            self.assertGreater(d["means"]["timings"]["goose"][b], d["means"]["timings"]["goose_opt"][b])

    def test_website_contains_goose_comparison(self):
        idx = (ROOT / "results" / "index.html").read_text()
        self.assertIn("Goose: Original vs. optimiert", idx)
        raw = (ROOT / "results" / "assets" / "site-data.js").read_text()
        data = json.loads(raw[raw.index("{"):raw.rindex(";")])
        self.assertIn("goose_opt", data["matrix"]["binarytrees"])
        self.assertIsNotNone(data.get("scaling"))
        self.assertIn('data-include-ref="goose"', idx)
    def test_historical_series_reference_goose(self):
        raw = (ROOT / "results" / "assets" / "site-data.js").read_text()
        data = json.loads(raw[raw.index("{"):raw.rindex(";")])
        s13 = [x for x in data["series"] if x["num"] == 13][0]
        self.assertIn("goose", s13["variants"])
        self.assertIn("goose_opt", s13["variants"])
        self.assertEqual(s13["refVariants"], ["goose", "goose_opt"])
        self.assertNotIn("goose", s13["measuredVariants"])
        html = (ROOT / "results" / "serie-13-erweiterung-python-javascript.html").read_text()
        self.assertIn("Referenz aus Messreihe 14", html)


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import bench_common


class BenchCommonTest(unittest.TestCase):
    def test_stats_single(self):
        s = bench_common.compute_stats([0.5])
        self.assertEqual(s["n"], 1)
        self.assertEqual(s["mean"], 0.5)
        self.assertEqual(s["ci95_low"], 0.5)

    def test_stats_multi(self):
        s = bench_common.compute_stats([0.4, 0.5, 0.6])
        self.assertEqual(s["n"], 3)
        self.assertAlmostEqual(s["mean"], 0.5)
        self.assertAlmostEqual(s["median"], 0.5)
        self.assertLess(s["ci95_low"], s["mean"])
        self.assertGreater(s["ci95_high"], s["mean"])
        self.assertIn("bootstrap_ci95_low", s)
        self.assertLess(s["bootstrap_ci95_low"], s["mean"])
        self.assertAlmostEqual(s["relative_spread"], 1.5)

    def test_environment(self):
        env = bench_common.collect_environment()
        self.assertIn("cpu_model", env)
        self.assertIn("loadavg", env)
        self.assertIn("timestamp", env)
        self.assertIn("startup_overhead_true_s", env)
        self.assertIn("startup_overhead_by_runtime_s", env)
        self.assertIn("affinity", env)
        self.assertIn("cgroup_memory_peak_supported", env)

    def test_compare_hash(self):
        import verify_outputs
        ref = {"fasta": {"c": {"status": "ok", "sha256": "abc"},
                         "rust": {"status": "ok", "sha256": "abc"}}}
        self.assertTrue(verify_outputs.compare_hash("fasta", "c", "abc", ref))
        self.assertFalse(verify_outputs.compare_hash("fasta", "c", "def", ref))
        self.assertEqual(verify_outputs.compare_hash("mandelbrot", "cpp", "abc", ref), "known_exception")
        self.assertIsNone(verify_outputs.compare_hash("nbody", "c", "abc", ref))

    def test_run_once_true(self):
        with tempfile.NamedTemporaryFile(delete=False) as tf:
            out = Path(tf.name)
        try:
            dt, rss = bench_common.run_once("c", "fasta", ["1000"], None, out)
            self.assertGreater(dt, 0)
            self.assertGreater(rss, 0)
            self.assertGreater(out.stat().st_size, 0)
            self.assertIn(b">ONE Homo sapiens alu", out.read_bytes()[:200])
        finally:
            out.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()

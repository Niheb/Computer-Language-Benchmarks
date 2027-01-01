#!/usr/bin/env python3
"""Misst die mit GCC gebauten goose_opt-Programme (Quellcode-vs-Compiler-Vergleich)
und kombiniert sie mit den vorhandenen goose- und goose_opt-Messungen (Clang)."""
import json
from pathlib import Path
import bench_common

ROOT = Path(__file__).resolve().parents[1]
BENCHMARKS = [
    ("binarytrees", ["21"], None),
    ("fannkuchredux", ["12"], None),
    ("fasta", ["25000000"], None),
    ("knucleotide", [], "bench_inputs/fasta25000000.txt"),
    ("mandelbrot", ["16000"], None),
    ("nbody", ["50000000"], None),
    ("pidigits", ["10000"], None),
    ("regexredux", [], "bench_inputs/fasta5000000.txt"),
    ("revcomp", [], "bench_inputs/fasta10000000.txt"),
    ("spectralnorm", ["5500"], None),
]
VARIANTS = ["goose", "goose_opt_gcc", "goose_opt"]
SOURCE = {"goose": "goose", "goose_opt": "goose_opt"}
RUNS = 5


def main():
    base = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())
    out = {"runs": RUNS, "variants": VARIANTS,
           "timings": {v: {} for v in VARIANTS},
           "rss_kb": {v: {} for v in VARIANTS},
           "means": {"timings": {v: {} for v in VARIANTS}, "rss_mib": {v: {} for v in VARIANTS}},
           "stats": {"timings": {v: {} for v in VARIANTS}, "rss_mib": {v: {} for v in VARIANTS}},
           "environment": bench_common.collect_environment()}
    for v in ("goose", "goose_opt"):
        for b, *_ in BENCHMARKS:
            out["timings"][v][b] = list(base["timings"][v][b])
            out["rss_kb"][v][b] = list(base["rss_kb"][v][b])
    v = "goose_opt_gcc"
    for b, args, stdin_file in BENCHMARKS:
        out["timings"][v][b] = []
        out["rss_kb"][v][b] = []
    for b, args, stdin_file in BENCHMARKS:
        bench_common.run_once_metrics(v, b, args, stdin_file)
    for run in range(RUNS):
        for b, args, stdin_file in BENCHMARKS:
            m = bench_common.run_once_metrics("goose_opt_gcc", b, args, stdin_file)
            out["timings"]["goose_opt_gcc"][b].append(m["seconds"])
            out["rss_kb"]["goose_opt_gcc"][b].append(m["rss_kb"])
            print(f"run {run+1}/{RUNS} {b:13s} goose_opt_gcc {m['seconds']:8.4f}s", flush=True)
    for v in VARIANTS:
        for b, *_ in BENCHMARKS:
            ts = out["timings"][v][b]
            rs = [x / 1024.0 for x in out["rss_kb"][v][b]]
            out["means"]["timings"][v][b] = sum(ts) / len(ts)
            out["means"]["rss_mib"][v][b] = sum(rs) / len(rs)
            out["stats"]["timings"][v][b] = bench_common.compute_stats(ts)
            out["stats"]["rss_mib"][v][b] = bench_common.compute_stats(rs)
    out["environment_end"] = bench_common.collect_environment()
    (ROOT / "data" / "goose_compiler_comparison.json").write_text(json.dumps(out, indent=2) + "\n")
    print("geschrieben: goose_compiler_comparison.json")


if __name__ == "__main__":
    main()

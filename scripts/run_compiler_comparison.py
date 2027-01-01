#!/usr/bin/env python3
"""Compilervergleich: C-Original und C-optimiert jeweils mit GCC und Clang."""
import json
import sys
from pathlib import Path

import bench_common

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ["c", "c_clang", "c_opt", "c_clang_opt"]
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


def main():
    runs = 5
    warmup = 1
    out_path = ROOT / "data" / "compiler_comparison.json"
    results = {"runs": runs, "versions": VERSIONS,
               "timings": {v: {b[0]: [] for b in BENCHMARKS} for v in VERSIONS},
               "rss_kb": {v: {b[0]: [] for b in BENCHMARKS} for v in VERSIONS},
               "cpu_user_s": {v: {b[0]: [] for b in BENCHMARKS} for v in VERSIONS},
               "meta": {b[0]: {"args": a, "stdin": s} for b, a, s in BENCHMARKS},
               "environment": bench_common.collect_environment()}
    for b, args, stdin_file in BENCHMARKS:
        for _ in range(warmup):
            for v in VERSIONS:
                bench_common.run_once_metrics(v, b, args, stdin_file)
    for run in range(runs):
        order = VERSIONS[run % len(VERSIONS):] + VERSIONS[:run % len(VERSIONS)]
        for b, args, stdin_file in BENCHMARKS:
            for v in order:
                m = bench_common.run_once_metrics(v, b, args, stdin_file)
                results["timings"][v][b].append(m["seconds"])
                results["rss_kb"][v][b].append(m["rss_kb"])
                if m.get("user_s") is not None:
                    results["cpu_user_s"][v][b].append(m["user_s"])
                out_path.write_text(json.dumps(results, indent=2))
                print(f"run {run+1}/{runs} {b:13s} {v:12s} {m['seconds']:8.4f}s", flush=True)
    means = {"timings": {v: {} for v in VERSIONS}, "rss_mib": {v: {} for v in VERSIONS}}
    stats = {"timings": {v: {} for v in VERSIONS}, "rss_mib": {v: {} for v in VERSIONS}}
    for v in VERSIONS:
        for b, *_ in BENCHMARKS:
            ts = results["timings"][v][b]
            rs = results["rss_kb"][v][b]
            means["timings"][v][b] = sum(ts) / len(ts)
            means["rss_mib"][v][b] = sum(rs) / len(rs) / 1024.0
            stats["timings"][v][b] = bench_common.compute_stats(ts)
            stats["rss_mib"][v][b] = bench_common.compute_stats([x / 1024.0 for x in rs])
    results["means"] = means
    results["stats"] = stats
    results["environment_end"] = bench_common.collect_environment()
    out_path.write_text(json.dumps(results, indent=2))
    print("geschrieben:", out_path)


if __name__ == "__main__":
    main()

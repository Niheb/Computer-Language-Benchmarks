#!/usr/bin/env python3
"""Skalierungsmessungen: Laufzeit, Speicher und CPU-Zeit ueber mehrere Eingabegroessen."""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import bench_common

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ["c", "c_opt", "rust", "rust_opt", "blood_opt", "goose", "goose_opt", "go", "go_opt",
            "cpp", "cpp_opt", "csharp", "csharp_opt", "python_jit", "python_opt",
            "javascript", "javascript_opt"]
SCALING = {
    "binarytrees": ([14, 16, 18], lambda n: [str(n)], None),
    "fannkuchredux": ([9, 10, 11], lambda n: [str(n)], None),
    "fasta": ([1000000, 5000000, 10000000], lambda n: [str(n)], None),
    "knucleotide": ([5000000, 10000000, 25000000], lambda n: [], lambda n: f"bench_inputs/fasta{n}.txt"),
    "mandelbrot": ([1000, 2000, 4000], lambda n: [str(n)], None),
    "nbody": ([500000, 1000000, 2000000], lambda n: [str(n)], None),
    "pidigits": ([1000, 5000, 10000], lambda n: [str(n)], None),
    "regexredux": ([5000000, 10000000, 25000000], lambda n: [], lambda n: f"bench_inputs/fasta{n}.txt"),
    "revcomp": ([5000000, 10000000, 25000000], lambda n: [], lambda n: f"bench_inputs/fasta{n}.txt"),
    "spectralnorm": ([500, 1000, 2000], lambda n: [str(n)], None),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--out", default="scaling_results.json")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--variants", nargs="*")
    ap.add_argument("--no-perf", action="store_true")
    args = ap.parse_args()
    benches = args.only or list(SCALING)
    out_path = ROOT / "data" / args.out
    selected = args.variants or VERSIONS
    if args.variants and out_path.exists():
        results = json.loads(out_path.read_text())
        for v in selected:
            if v not in results["variants"]:
                results["variants"].append(v)
        results["runs"] = max(results.get("runs", 0), args.runs)
        results["environment"] = bench_common.collect_environment()
    else:
        results = {
            "runs": args.runs,
            "warmup": args.warmup,
            "variants": selected,
            "benchmarks": {},
            "environment": bench_common.collect_environment(),
        }
    # Inputdateien pruefen
    for b in benches:
        for n in SCALING[b][0]:
            fn = SCALING[b][2](n) if SCALING[b][2] else None
            if fn and not (ROOT / fn).exists():
                raise SystemExit(f"fehlende Eingabedatei: {fn}")
    for b in benches:
        sizes, argf, stdinf = SCALING[b]
        existing = results["benchmarks"].get(b)
        bench = existing if existing else {"sizes": sizes, "points": []}
        by_size = {p["size"]: p for p in bench.get("points", [])}
        new_points = []
        for n in sizes:
            argv = argf(n)
            stdin_file = stdinf(n) if stdinf else None
            point = by_size.get(n)
            if point is None:
                point = {
                    "size": n, "args": argv, "stdin": stdin_file,
                    "timings": {}, "rss_kb": {}, "cpu_user_s": {}, "cpu_sys_s": {},
                    "instructions": {},
                }
            for v in results.get("variants", VERSIONS):
                point["timings"].setdefault(v, [])
                point["rss_kb"].setdefault(v, [])
                point["cpu_user_s"].setdefault(v, [])
                point["cpu_sys_s"].setdefault(v, [])
            for v in selected:
                point["timings"][v] = []
                point["rss_kb"][v] = []
                point["cpu_user_s"][v] = []
                point["cpu_sys_s"][v] = []
            new_points.append(point)
        bench["sizes"] = sizes
        bench["points"] = new_points
        results["benchmarks"][b] = bench
    out_path.write_text(json.dumps(results, indent=2))
    for b in benches:
        bench = results["benchmarks"][b]
        print(f"== Skalierung {b}: Groessen {bench['sizes']}", flush=True)
        # Aufwaermlaeufe
        for _ in range(args.warmup):
            for v in selected:
                for pt in bench["points"]:
                    bench_common.run_once_metrics(v, b, pt["args"], pt["stdin"])
        for run in range(args.runs):
            order = selected[run % len(selected):] + selected[:run % len(selected)]
            for v in order:
                for pi, pt in enumerate(bench["points"]):
                    if v not in pt["timings"]:
                        pt["timings"][v] = []; pt["rss_kb"][v] = []
                        pt["cpu_user_s"][v] = []; pt["cpu_sys_s"][v] = []
                    m = bench_common.run_once_metrics(v, b, pt["args"], pt["stdin"])
                    pt["timings"][v].append(m["seconds"])
                    pt["rss_kb"][v].append(m["rss_kb"])
                    if m.get("user_s") is not None:
                        pt["cpu_user_s"][v].append(m["user_s"])
                        pt["cpu_sys_s"][v].append(m["sys_s"])
                    out_path.write_text(json.dumps(results, indent=2))
                    print(f"run {run+1}/{args.runs} {b:13s} n={pt['size']:<9} {v:13s} "
                          f"{m['seconds']:9.4f}s {m['rss_kb']/1024.0:8.1f} MiB", flush=True)
        # Instruktionen einmalig an der kleinsten Groesse (perf stat)
        if not args.no_perf:
            pt = bench["points"][0]
            for v in selected:
                ins = bench_common.measure_instructions(v, b, pt["args"], pt["stdin"])
                if ins is not None:
                    pt["instructions"][v] = ins
            out_path.write_text(json.dumps(results, indent=2))
    results["environment_end"] = bench_common.collect_environment()
    out_path.write_text(json.dumps(results, indent=2))
    print("geschrieben:", out_path)


if __name__ == "__main__":
    main()

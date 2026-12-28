#!/usr/bin/env python3
"""Skalierungsmessungen: Laufzeit, Speicher und CPU-Zeit ueber mehrere Eingabegroessen."""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import bench_common

ROOT = Path(__file__).resolve().parent
VERSIONS = ["c", "c_opt", "rust", "rust_opt", "blood", "go", "go_opt", "cpp", "cpp_opt",
            "csharp", "csharp_opt", "python_jit", "python_opt", "javascript", "javascript_opt"]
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
    ap.add_argument("--no-perf", action="store_true")
    args = ap.parse_args()
    benches = args.only or list(SCALING)
    out_path = ROOT / args.out
    results = {
        "runs": args.runs,
        "warmup": args.warmup,
        "variants": VERSIONS,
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
        bench = {"sizes": sizes, "points": []}
        for n in sizes:
            argv = argf(n)
            stdin_file = stdinf(n) if stdinf else None
            bench["points"].append({
                "size": n, "args": argv, "stdin": stdin_file,
                "timings": {v: [] for v in VERSIONS},
                "rss_kb": {v: [] for v in VERSIONS},
                "cpu_user_s": {v: [] for v in VERSIONS},
                "cpu_sys_s": {v: [] for v in VERSIONS},
                "instructions": {},
            })
        results["benchmarks"][b] = bench
    out_path.write_text(json.dumps(results, indent=2))
    for b in benches:
        bench = results["benchmarks"][b]
        print(f"== Skalierung {b}: Groessen {bench['sizes']}", flush=True)
        # Aufwaermlaeufe
        for _ in range(args.warmup):
            for v in VERSIONS:
                for pt in bench["points"]:
                    bench_common.run_once_metrics(v, b, pt["args"], pt["stdin"])
        for run in range(args.runs):
            # Variantenreihenfolge rotieren
            order = VERSIONS[run % len(VERSIONS):] + VERSIONS[:run % len(VERSIONS)]
            for v in order:
                for pi, pt in enumerate(bench["points"]):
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
            for v in VERSIONS:
                ins = bench_common.measure_instructions(v, b, pt["args"], pt["stdin"])
                if ins is not None:
                    pt["instructions"][v] = ins
            out_path.write_text(json.dumps(results, indent=2))
    results["environment_end"] = bench_common.collect_environment()
    out_path.write_text(json.dumps(results, indent=2))
    print("geschrieben:", out_path)


if __name__ == "__main__":
    main()

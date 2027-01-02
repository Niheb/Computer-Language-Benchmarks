#!/usr/bin/env python3
"""Misst die Multicore-Skalierung der optimierten Varianten fuer mehrere Benchmarks.

CPU-Bindung ueber taskset (BENCH_CPU_AFFINITY) und Thread-Limits ueber die ueblichen
Umgebungsvariablen der Laufzeiten. Gemessen werden 1, 2, 4, 6 und 12 logische CPUs.
Ausgabe: parallel_scaling.json (Struktur: tests -> benchmark -> variants)
"""
import argparse
import json
import statistics
from pathlib import Path

import bench_common

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "parallel_scaling.json"
DEFAULT_TESTS = ["binarytrees", "mandelbrot", "spectralnorm", "knucleotide", "revcomp"]
VERSIONS = ["rust_opt", "blood_opt", "csharp_opt", "c_opt", "cpp_opt", "go_opt", "goose_opt"]
LEVELS = [(1, "0"), (2, "0,1"), (4, "0-3"), (6, "0-5"), (12, "0-11")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests", default="", help="kommagetrennte Tests (leer = Standardauswahl)")
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--variants", default="", help="kommagetrennte Varianten (leer = alle 7 optimierten)")
    args = ap.parse_args()
    tests = [t.strip() for t in args.tests.split(",") if t.strip()] or DEFAULT_TESTS
    versions = [v.strip() for v in args.variants.split(",") if v.strip()] or VERSIONS
    meta_all = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())["meta"]
    payload = {
        "method": "taskset-CPU-Bindung + Thread-Limits (OMP_NUM_THREADS, RAYON_NUM_THREADS, BLOOD_THREADS, GOMAXPROCS, DOTNET_PROCESSOR_COUNT); 2 Laeufe je Stufe, Median; Speedup = T(1)/T(n), Effizienz = Speedup/n.",
        "threads": [n for n, _ in LEVELS],
        "tests": tests,
        "benchmarks": {},
    }
    for bench in tests:
        meta = meta_all[bench]
        argv, stdin_file = meta["args"], meta["stdin"]
        entry = {"args": argv, "stdin": stdin_file, "variants": {}}
        print(f"== Skalierung {bench} (args={argv})", flush=True)
        for v in versions:
            runs_by_threads = {}
            for n, affinity in LEVELS:
                bench_common.ENV["BENCH_CPU_AFFINITY"] = affinity
                bench_common.ENV["OMP_NUM_THREADS"] = str(n)
                bench_common.ENV["RAYON_NUM_THREADS"] = str(n)
                bench_common.ENV["BLOOD_THREADS"] = str(n)
                bench_common.ENV["GOMAXPROCS"] = str(n)
                bench_common.ENV["DOTNET_PROCESSOR_COUNT"] = str(n)
                rows = []
                for run in range(args.runs):
                    m = bench_common.run_once_metrics(v, bench, argv, stdin_file)
                    wall = m["seconds"]
                    user, sysc = m["user_s"], m["sys_s"]
                    rows.append({
                        "wall_s": wall, "user_s": user, "sys_s": sysc,
                        "cpu_s": (user + sysc) if user is not None else None,
                        "ratio": ((user + sysc) / wall) if (user is not None and wall > 0) else None,
                    })
                    print(f"{bench:12s} {v:12s} {n:2d} CPUs Lauf {run+1}/{args.runs}: {wall:7.3f}s", flush=True)
                runs_by_threads[str(n)] = rows
            medians = {str(n): statistics.median([r["wall_s"] for r in runs_by_threads[str(n)]]) for n, _ in LEVELS}
            base = medians["1"]
            entry["variants"][v] = {}
            for n, _ in LEVELS:
                s = str(n)
                entry["variants"][v][s] = {
                    "threads": n, "wall_median_s": medians[s], "runs": runs_by_threads[s],
                    "speedup": base / medians[s] if medians[s] > 0 else None,
                    "efficiency_pct": (base / medians[s]) / n * 100.0 if medians[s] > 0 else None,
                }
            print(f"== {bench} {v}: " + " ".join(f"{n}:{entry['variants'][v][str(n)]['speedup']:.2f}x" for n, _ in LEVELS), flush=True)
        payload["benchmarks"][bench] = entry
        OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print("geschrieben:", OUT)

if __name__ == "__main__":
    main()
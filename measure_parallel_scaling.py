#!/usr/bin/env python3
"""Misst die Multicore-Skalierung der optimierten Varianten am Benchmark binarytrees.

CPU-Bindung ueber taskset (BENCH_CPU_AFFINITY) und Thread-Limits ueber die ueblichen
Umgebungsvariablen der Laufzeiten: OMP_NUM_THREADS, RAYON_NUM_THREADS, BLOOD_THREADS,
GOMAXPROCS, DOTNET_PROCESSOR_COUNT. Gemessen werden 1, 2, 4, 6 und 12 logische CPUs
(0 = physische Kerne 0..5, 12 = zusaetzlich SMT-Geschwister).

Ausgabe: parallel_scaling.json
"""
import json
import statistics
from pathlib import Path

import bench_common

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "parallel_scaling.json"
BENCH = "binarytrees"
VERSIONS = ["rust_opt", "blood", "csharp_opt", "c_opt", "cpp_opt", "go_opt", "goose_opt"]
LEVELS = [(1, "0"), (2, "0,1"), (4, "0-3"), (6, "0-5"), (12, "0-11")]


def main():
    meta = json.loads((ROOT / "bench_results_python_js_opt.json").read_text())["meta"][BENCH]
    args, stdin_file = meta["args"], meta["stdin"]
    results = {"benchmark": BENCH, "args": args, "threads": [n for n, _ in LEVELS],
               "method": "binarytrees 21; taskset-CPU-Bindung + Thread-Limits (OMP_NUM_THREADS, "
                         "RAYON_NUM_THREADS, BLOOD_THREADS, GOMAXPROCS, DOTNET_PROCESSOR_COUNT); "
                         "2 Laeufe je Stufe, Median; Speedup = T(1)/T(n), Effizienz = Speedup/n.",
               "variants": {}}
    for v in VERSIONS:
        runs_by_threads = {}
        for n, affinity in LEVELS:
            bench_common.ENV["BENCH_CPU_AFFINITY"] = affinity
            bench_common.ENV["OMP_NUM_THREADS"] = str(n)
            bench_common.ENV["RAYON_NUM_THREADS"] = str(n)
            bench_common.ENV["BLOOD_THREADS"] = str(n)
            bench_common.ENV["GOMAXPROCS"] = str(n)
            bench_common.ENV["DOTNET_PROCESSOR_COUNT"] = str(n)
            rows = []
            for run in range(2):
                m = bench_common.run_once_metrics(v, BENCH, args, stdin_file)
                wall = m["seconds"]
                user, sysc = m["user_s"], m["sys_s"]
                rows.append({
                    "wall_s": wall, "user_s": user, "sys_s": sysc,
                    "cpu_s": (user + sysc) if user is not None else None,
                    "ratio": ((user + sysc) / wall) if (user is not None and wall > 0) else None,
                })
                print(f"{v:12s} {n:2d} CPUs Lauf {run+1}/2: {wall:7.3f}s ratio={rows[-1]['ratio'] if rows[-1]['ratio'] is not None else float('nan'):5.2f}", flush=True)
            runs_by_threads[str(n)] = rows
        medians = {str(n): statistics.median([r["wall_s"] for r in runs_by_threads[str(n)]]) for n, _ in LEVELS}
        base = medians["1"]
        for n, _ in LEVELS:
            s = str(n)
            results["variants"].setdefault(v, {})[s] = {
                "threads": n,
                "wall_median_s": medians[s],
                "runs": runs_by_threads[s],
                "speedup": base / medians[s] if medians[s] > 0 else None,
                "efficiency_pct": (base / medians[s]) / n * 100.0 if medians[s] > 0 else None,
            }
        OUT.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        print(f"== {v}: " + " ".join(f"{n}:{results['variants'][v][str(n)]['speedup']:.2f}x" for n, _ in LEVELS), flush=True)
    print("geschrieben:", OUT)


if __name__ == "__main__":
    main()

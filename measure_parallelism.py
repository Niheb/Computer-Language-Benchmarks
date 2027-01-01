#!/usr/bin/env python3
"""Misst die Parallelitaetseffizienz (CPU-Zeit / Wall-Clock-Zeit) je Variante.

Dedizierte Messung am Benchmark binarytrees (Argument 21), der in vielen Varianten
parallelisiert ist. Pro Variante werden 2 Laeufe mit bench_runner gemessen; angegeben
wird der Median von CPU-Zeit / Wandzeit (>1 = echte Parallelitaet, ~1 = single-thread).

Ausgabe: parallelism.json
"""
import json
import statistics
from pathlib import Path

import bench_common

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "parallelism.json"
BENCH = "binarytrees"
VERSIONS = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt",
            "blood_orig", "blood", "goose", "goose_opt", "go", "go_opt",
            "csharp", "csharp_opt", "python_jit", "python_opt",
            "javascript", "javascript_opt"]


def main():
    meta = json.loads((ROOT / "bench_results_python_js_opt.json").read_text())["meta"][BENCH]
    args, stdin_file = meta["args"], meta["stdin"]
    variants = {}
    for v in VERSIONS:
        rows = []
        for run in range(2):
            m = bench_common.run_once_metrics(v, BENCH, args, stdin_file)
            wall = m["seconds"]
            user = m["user_s"]
            sysc = m["sys_s"]
            ratio = (user + sysc) / wall if (user is not None and wall > 0) else None
            rows.append({"wall_s": wall, "user_s": user, "sys_s": sysc, "ratio": ratio})
            print(f"{v:14s} Lauf {run+1}/2: wall={wall:7.3f}s user={user:7.3f}s sys={sysc:6.3f}s ratio={ratio:5.2f}", flush=True)
        ratios = [r["ratio"] for r in rows if r["ratio"] is not None]
        variants[v] = {
            "runs": rows,
            "median_ratio": statistics.median(ratios),
            "min_ratio": min(ratios),
            "max_ratio": max(ratios),
            "median_wall_s": statistics.median([r["wall_s"] for r in rows]),
            "median_cpu_s": statistics.median([r["user_s"] + r["sys_s"] for r in rows]),
        }
    out = {
        "benchmark": BENCH,
        "args": args,
        "method": "CPU-Zeit (User+System) / Wall-Clock-Zeit mit bench_runner, 2 Laeufe je Variante, Median; >1 bedeutet parallele CPU-Nutzung, ~1 Single-Thread.",
        "variants": variants,
    }
    OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("geschrieben:", OUT)


if __name__ == "__main__":
    main()

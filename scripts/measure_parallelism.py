#!/usr/bin/env python3
"""Misst die Parallelitaetseffizienz (CPU-Zeit / Wall-Clock-Zeit) je Variante fuer mehrere Tests.

Pro Test und Variante werden 2 Laeufe mit bench_runner gemessen; angegeben wird der Median
von CPU-Zeit / Wandzeit (>1 = echte Parallelitaet, ~1 = single-thread).

Ausgabe: parallelism.json (Struktur: tests -> benchmark -> variants)
"""
import argparse
import json
import statistics
from pathlib import Path

import bench_common

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "parallelism.json"
DEFAULT_TESTS = ["binarytrees", "fasta", "knucleotide", "pidigits", "regexredux", "revcomp"]
VERSIONS = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt",
            "blood_orig", "blood", "goose", "goose_opt", "go", "go_opt",
            "csharp", "csharp_opt", "python_jit", "python_opt",
            "javascript", "javascript_opt"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests", default="", help="kommagetrennte Tests (leer = Standardauswahl)")
    ap.add_argument("--runs", type=int, default=2)
    args_cli = ap.parse_args()
    tests = [t.strip() for t in args_cli.tests.split(",") if t.strip()] or DEFAULT_TESTS
    meta_all = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())["meta"]

    if OUT.exists():
        try:
            payload = json.loads(OUT.read_text())
        except Exception:
            payload = {}
    else:
        payload = {}
    if "benchmarks" not in payload:
        payload = {"method": "CPU-Zeit (User+System) / Wall-Clock-Zeit mit bench_runner, 2 Laeufe je Variante, Median; >1 bedeutet parallele CPU-Nutzung, ~1 Single-Thread.", "tests": [], "benchmarks": {}}
    payload["method"] = ("CPU-Zeit (User+System) / Wall-Clock-Zeit mit bench_runner, 2 Laeufe je Variante, "
                         "Median; >1 bedeutet parallele CPU-Nutzung, ~1 Single-Thread.")
    payload["tests"] = sorted(set(payload.get("tests", [])) | set(tests), key=lambda t: DEFAULT_TESTS.index(t) if t in DEFAULT_TESTS else 999)

    for bench in tests:
        meta = meta_all[bench]
        argv, stdin_file = meta["args"], meta["stdin"]
        entry = {"args": argv, "stdin": stdin_file, "variants": {}}
        print(f"== Test {bench} (args={argv}, stdin={stdin_file})", flush=True)
        for v in VERSIONS:
            rows = []
            for run in range(args_cli.runs):
                m = bench_common.run_once_metrics(v, bench, argv, stdin_file)
                wall = m["seconds"]
                user = m["user_s"]
                sysc = m["sys_s"]
                ratio = (user + sysc) / wall if (user is not None and wall > 0) else None
                rows.append({"wall_s": wall, "user_s": user, "sys_s": sysc, "ratio": ratio})
                print(f"{bench:12s} {v:14s} Lauf {run+1}/{args_cli.runs}: wall={wall:7.3f}s ratio={ratio if ratio is not None else float('nan'):5.2f}", flush=True)
            ratios = [r["ratio"] for r in rows if r["ratio"] is not None]
            entry["variants"][v] = {
                "runs": rows,
                "median_ratio": statistics.median(ratios) if ratios else None,
                "min_ratio": min(ratios) if ratios else None,
                "max_ratio": max(ratios) if ratios else None,
                "median_wall_s": statistics.median([r["wall_s"] for r in rows]),
                "median_cpu_s": statistics.median([r["user_s"] + r["sys_s"] for r in rows]),
            }
        payload["benchmarks"][bench] = entry
        OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print("geschrieben:", OUT)
    for t in payload["tests"]:
        if t in payload["benchmarks"]:
            vs = payload["benchmarks"][t]["variants"]
            top = sorted(vs.items(), key=lambda kv: -(kv[1]["median_ratio"] or 0))[:3]
            print(f"  {t:14s} " + ", ".join(f"{v}={r['median_ratio']:.2f}x" for v, r in top))


if __name__ == "__main__":
    main()

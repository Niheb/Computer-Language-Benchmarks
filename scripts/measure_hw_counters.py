#!/usr/bin/env python3
"""Misst Hardware-Zaehler mit perf stat fuer Benchmarks und Varianten.

Standard: alle zehn Benchmarks, die sieben optimierten kompilierten Varianten, 2 Laeufe je
Benchmark/Variante (Median der Zaehler). Vorhandene Daten in hw_counters.json werden uebernommen
(z. B. die unoptimierten Varianten fuer binarytrees aus der ersten Messung).

Struktur: tests -> benchmarks.<bench>.variants.<variante> mit counts/ipc/... und runs.
"""
import argparse
import json
import statistics
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "hw_counters.json"
BENCH_ALL = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
             "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
DEFAULT_VERSIONS = ["c_opt", "cpp_opt", "rust_opt", "blood_opt", "csharp_opt", "go_opt", "goose_opt"]
EVENTS = ["instructions:u", "cycles:u", "branches:u", "branch-misses:u", "cache-references:u", "cache-misses:u"]


def parse_perf(stderr):
    counts = {}
    for line in stderr.splitlines():
        parts = line.strip().split(",")
        if len(parts) >= 3 and parts[2] in EVENTS:
            try:
                counts[parts[2]] = int(parts[0].replace(" ", ""))
            except ValueError:
                pass
    return counts


def derive(counts, elapsed):
    ins = counts.get("instructions:u")
    cyc = counts.get("cycles:u")
    br = counts.get("branches:u")
    bm = counts.get("branch-misses:u")
    cr = counts.get("cache-references:u")
    cm = counts.get("cache-misses:u")
    return {
        "elapsed_s": elapsed,
        "counts": counts,
        "ipc": ins / cyc if ins and cyc else None,
        "branch_miss_pct": bm / br * 100.0 if bm is not None and br else None,
        "cache_miss_pct": cm / cr * 100.0 if cm is not None and cr else None,
        "cpi": cyc / ins if ins and cyc else None,
    }


def run_once(variant, bench, meta):
    args, stdin_file = meta["args"], meta["stdin"]
    exe = ROOT / "build" / variant / bench
    if not exe.exists():
        return None, f"Binary fehlt: {exe}"
    cmd = ["perf", "stat", "-x,", "-e", ",".join(EVENTS), "--", str(exe)] + list(args)
    fh = open(ROOT / stdin_file, "rb") if stdin_file else subprocess.DEVNULL
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, stdin=fh, stdout=subprocess.DEVNULL,
                              stderr=subprocess.PIPE, text=True, timeout=300)
    finally:
        if stdin_file:
            fh.close()
    elapsed = time.perf_counter() - t0
    counts = parse_perf(proc.stderr)
    entry = derive(counts, elapsed)
    entry["returncode"] = proc.returncode
    if proc.returncode != 0 and not counts:
        entry["error"] = proc.stderr.strip()[-300:]
    return entry, None


def load_existing():
    if not OUT.exists():
        return {"method": "", "events": EVENTS, "tests": [], "benchmarks": {}}
    try:
        d = json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:
        return {"method": "", "events": EVENTS, "tests": [], "benchmarks": {}}
    if "benchmarks" in d:
        d.setdefault("events", EVENTS)
        d.setdefault("tests", list(d["benchmarks"].keys()))
        return d
    bench = d.get("benchmark", "binarytrees")
    meta = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())["meta"][bench]
    return {
        "method": d.get("method", ""),
        "events": EVENTS,
        "tests": [bench],
        "benchmarks": {bench: {"args": d.get("args", meta.get("args")),
                               "stdin": meta.get("stdin"),
                               "variants": d.get("variants", {})}},
    }


def aggregate(entry):
    """Median ueber Laeufe; Einzellaeufe bleiben unter runs erhalten."""
    runs = entry.get("runs") or []
    if not runs:
        return entry
    events = list(EVENTS)
    med_counts = {}
    for ev in events:
        vals = [r.get("counts", {}).get(ev) for r in runs if r.get("counts", {}).get(ev) is not None]
        if vals:
            med_counts[ev] = int(statistics.median(vals))
    elapsed = statistics.median([r.get("elapsed_s") for r in runs if r.get("elapsed_s") is not None] or [0.0])
    agg = derive(med_counts, elapsed)
    agg["runs"] = runs
    agg["n_runs"] = len(runs)
    return agg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests", default="all", help="kommagetrennte Benchmarks oder 'all' (Standard)")
    ap.add_argument("--variants", default="", help="kommagetrennte Varianten (leer = sieben optimierte kompilierte)")
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--force", action="store_true", help="auch vorhandene Eintraege neu messen")
    args_cli = ap.parse_args()
    if args_cli.tests.strip() == "all" or not args_cli.tests.strip():
        tests = BENCH_ALL
    else:
        tests = [t.strip() for t in args_cli.tests.split(",") if t.strip()]
    variants = [v.strip() for v in args_cli.variants.split(",") if v.strip()] or DEFAULT_VERSIONS
    meta_all = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())["meta"]
    out = load_existing()
    out["events"] = EVENTS
    out["tests"] = [t for t in BENCH_ALL if t in tests or t in out.get("benchmarks", {})]
    out["method"] = ("perf stat -x, mit Events instructions:u, cycles:u, branches:u, branch-misses:u, "
                     "cache-references:u, cache-misses:u; je Benchmark/Variante 2 Laeufe, Median der Zaehler; "
                     "unoptimierte Varianten fuer binarytrees stammen aus der ersten Ein-Run-Messung.")
    out.setdefault("benchmarks", {})
    for bench in tests:
        meta = meta_all[bench]
        binfo = out["benchmarks"].setdefault(bench, {
            "args": meta["args"], "stdin": meta["stdin"], "variants": {},
        })
        binfo.setdefault("args", meta["args"])
        binfo.setdefault("stdin", meta["stdin"])
        for v in variants:
            existing = binfo["variants"].get(v)
            if existing and not args_cli.force and existing.get("runs"):
                # vorhandene Mehrfachmessung behalten
                print(f"{bench:13s} {v:12s} vorhanden (n={len(existing.get('runs', []))}), uebersprungen", flush=True)
                continue
            runs = []
            for run in range(args_cli.runs):
                entry, err = run_once(v, bench, meta)
                if err:
                    print(f"{bench} {v}: {err}", flush=True)
                    break
                runs.append(entry)
                print(f"{bench:13s} {v:12s} Lauf {run+1}/{args_cli.runs}: {entry['elapsed_s']:7.3f}s "
                      f"ipc={entry['ipc'] or 0:5.2f} cm%={entry['cache_miss_pct'] or 0:5.2f}", flush=True)
            if runs:
                binfo["variants"][v] = aggregate({"runs": runs})
                OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        # tests in kanonischer Reihenfolge
        out["tests"] = [t for t in BENCH_ALL if t in out["benchmarks"]]
        OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("geschrieben:", OUT)


if __name__ == "__main__":
    main()
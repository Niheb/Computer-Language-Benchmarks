#!/usr/bin/env python3
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

import bench_cache
import code_lines

ROOT = Path(__file__).resolve().parent
RUNNER = ROOT / "bench_runner"
RUNS = 5
MAX_RUNS = 15
SPREAD_LIMIT = 1.25
# LC_ALL=C: .NET formatiert Zahlen sonst je nach Locale mit Komma.
ENV = dict(os.environ, LC_ALL="C", LANG="C")
VERSIONS = ["c", "c_opt", "rust", "rust_opt", "blood", "go", "go_opt", "cpp", "cpp_opt", "csharp", "csharp_opt", "python_jit", "python_opt", "javascript", "javascript_opt"]
BENCHMARKS = [
    ("binarytrees", ["21"], None, "21"),
    ("fannkuchredux", ["12"], None, "12"),
    ("fasta", ["25000000"], None, "25000000"),
    ("knucleotide", [], "bench_inputs/fasta25000000.txt", "fasta 25000000 (243 MiB)"),
    ("mandelbrot", ["16000"], None, "16000"),
    ("nbody", ["50000000"], None, "50000000"),
    ("pidigits", ["10000"], None, "10000"),
    ("regexredux", [], "bench_inputs/fasta5000000.txt", "fasta 5000000 (49 MiB)"),
    ("revcomp", [], "bench_inputs/fasta10000000.txt", "fasta 10000000 (97 MiB)"),
    ("spectralnorm", ["5500"], None, "5500"),
]

args_cli = sys.argv[1:]
FORCE = "--force" in args_cli
WARMUP = "--no-warmup" not in args_cli
VERIFY_OUTPUTS = "--no-verify-outputs" not in args_cli
positional = [a for a in args_cli if not a.startswith("--")]
out_json = ROOT / (positional[0] if positional else "bench_results_final.json")

fingerprints = {
    v: {name: bench_cache.fingerprint(v, name, ROOT) for name, *_ in BENCHMARKS}
    for v in VERSIONS
}
cache = {} if FORCE else bench_cache.load_cache(ROOT)

results = {
    "runs": RUNS,
    "versions": VERSIONS,
    "timings": {v: {b[0]: [] for b in BENCHMARKS} for v in VERSIONS},
    "rss_kb": {v: {b[0]: [] for b in BENCHMARKS} for v in VERSIONS},
    "fingerprints": fingerprints,
    "status": {v: {} for v in VERSIONS},
    "meta": {},
}
_cl = code_lines.compute(variants=VERSIONS, benchmarks=[b[0] for b in BENCHMARKS])["variants"]
results["code_lines"] = {
    v: {n: _cl[v]["benchmarks"][n] for n, *_ in BENCHMARKS} for v in VERSIONS
}
results["code_lines_source"] = "measured"

pending = set()
for name, *_ in BENCHMARKS:
    for v in VERSIONS:
        entry = cache.get((v, name, fingerprints[v][name]))
        if entry and len(entry[0]) >= RUNS and len(entry[1]) >= 1:
            results["timings"][v][name] = list(entry[0])
            results["rss_kb"][v][name] = list(entry[1])
            results["status"][v][name] = "cached"
        else:
            results["status"][v][name] = "pending"
            pending.add((v, name))


def run_once(version, name, args, stdin_file):
    exe = ROOT / "build" / version / name
    cmd = [str(RUNNER), str(exe)] + args
    stdin_path = (ROOT / stdin_file) if stdin_file else None
    fh = open(stdin_path, "rb") if stdin_path else subprocess.DEVNULL
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, stdin=fh, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, env=ENV)
    finally:
        if stdin_path:
            fh.close()
    wall = time.perf_counter() - t0
    parts = proc.stdout.strip().split()
    if proc.returncode != 0 or len(parts) < 3:
        raise SystemExit(f"FAIL {version}/{name}: rc={proc.returncode} out={proc.stdout!r} err={proc.stderr!r}")
    dt = float(parts[0])
    rss_kb = int(parts[1])
    code = int(parts[2])
    if code != 0:
        raise SystemExit(f"FAIL target {version}/{name}: exit={code} stderr={proc.stderr[:300]}")
    return dt, rss_kb


def compute_stats(values):
    n = len(values)
    mean = sum(values) / n
    if n > 1:
        sd = statistics.stdev(values)
        ci = 1.96 * sd / (n ** 0.5)
        med = statistics.median(values)
    else:
        sd = ci = 0.0
        med = values[0]
    return {
        "n": n, "mean": mean, "stdev": sd, "ci95_low": mean - ci, "ci95_high": mean + ci,
        "median": med, "min": min(values), "max": max(values),
        "relative_spread": max(values) / min(values) if min(values) > 0 else None,
    }


def save():
    means = {"timings": {v: {} for v in VERSIONS}, "rss_mib": {v: {} for v in VERSIONS}}
    stats = {"timings": {v: {} for v in VERSIONS}, "rss_mib": {v: {} for v in VERSIONS}}
    for name, args, stdin_file, desc in BENCHMARKS:
        results["meta"][name] = {"args": args, "stdin": stdin_file, "desc": desc}
        for v in VERSIONS:
            ts = results["timings"][v][name]
            rs = results["rss_kb"][v][name]
            if ts:
                means["timings"][v][name] = sum(ts) / len(ts)
                stats["timings"][v][name] = compute_stats(ts)
            if rs:
                rss_mib = [kb / 1024.0 for kb in rs]
                means["rss_mib"][v][name] = sum(rss_mib) / len(rss_mib)
                stats["rss_mib"][v][name] = compute_stats(rss_mib)
    results["means"] = means
    results["stats"] = stats
    out_json.write_text(json.dumps(results, indent=2))


save()
cached_count = sum(1 for v in VERSIONS for n, *_ in BENCHMARKS if results["status"][v][n] == "cached")
print(f"[cache] {cached_count} Tests unveraendert uebernommen, {len(pending)} neu zu messen"
      + (" (--force)" if FORCE else ""), flush=True)
for v in VERSIONS:
    for name, *_ in BENCHMARKS:
        if results["status"][v][name] != "cached":
            print(f"[cache] neu messen: {v}/{name}", flush=True)

# Ein Aufwärmlauf je neuem Test (nicht gewertet)
if WARMUP and pending:
    print(f"[warmup] {len(pending)} Tests", flush=True)
    for v in VERSIONS:
        for name, args, stdin_file, desc in BENCHMARKS:
            if (v, name) in pending:
                run_once(v, name, args, stdin_file)

for run in range(RUNS):
    order = VERSIONS[run % len(VERSIONS):] + VERSIONS[:run % len(VERSIONS)]
    for name, args, stdin_file, desc in BENCHMARKS:
        for version in order:
            if (version, name) not in pending:
                continue
            dt, rss_kb = run_once(version, name, args, stdin_file)
            results["timings"][version][name].append(dt)
            results["rss_kb"][version][name].append(rss_kb)
            if len(results["timings"][version][name]) == RUNS:
                results["status"][version][name] = "measured"
            save()
            print(f"run {run+1}/{RUNS} {name:14s} {version:5s} {dt:8.4f}s {rss_kb/1024.0:8.1f} MiB", flush=True)

# Ausreißerbehandlung: Tests mit max/min > SPREAD_LIMIT bis MAX_RUNS nachmessen
for run in range(RUNS, MAX_RUNS):
    noisy = []
    for v in VERSIONS:
        for name, *_ in BENCHMARKS:
            if (v, name) in pending:
                ts = results["timings"][v][name]
                if len(ts) < MAX_RUNS and min(ts) > 0 and max(ts) / min(ts) > SPREAD_LIMIT:
                    noisy.append((v, name))
    if not noisy:
        break
    for v, name in noisy:
        args, stdin_file = next((a, s) for n, a, s, d in BENCHMARKS if n == name)
        dt, rss_kb = run_once(v, name, args, stdin_file)
        results["timings"][v][name].append(dt)
        results["rss_kb"][v][name].append(rss_kb)
        save()
        ts = results["timings"][v][name]
        print(f"extra {run+1}/{MAX_RUNS} {name:14s} {v:5s} {dt:8.4f}s spread={max(ts)/min(ts):.2f}", flush=True)

print("--- MEANS ---")
for name, *_ in BENCHMARKS:
    t = results["means"]["timings"]
    m = results["means"]["rss_mib"]
    print(name, " ".join(f"{v}={t[v][name]:.4f}s/{m[v][name]:.1f}MiB" for v in VERSIONS))

# Ausgaben der geänderten Benchmarks automatisch verifizieren
if VERIFY_OUTPUTS and pending:
    changed = sorted({name for v, name in pending})
    print("[verify] Ausgaben prüfen für:", ", ".join(changed), flush=True)
    subprocess.run([sys.executable, str(ROOT / "verify_outputs.py"),
                    "--benchmarks", *changed, "--force"], check=False)

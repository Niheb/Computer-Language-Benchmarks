#!/usr/bin/env python3
"""Misst Hardware-Zaehler mit perf stat am Benchmark binarytrees 21."""
import json, subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "hw_counters.json"
BENCH = "binarytrees"
VERSIONS = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt",
            "blood_orig", "blood", "goose", "goose_opt", "go", "go_opt",
            "csharp", "csharp_opt", "python_jit", "python_opt",
            "javascript", "javascript_opt"]
EVENTS = ["instructions:u", "cycles:u", "branches:u", "branch-misses:u", "cache-references:u", "cache-misses:u"]

def main():
    meta = json.loads((ROOT / "bench_results_python_js_opt.json").read_text())["meta"][BENCH]
    args, stdin_file = meta["args"], meta["stdin"]
    out = {"benchmark": BENCH, "args": args,
           "method": "perf stat -x, mit Events instructions:u, cycles:u, branches:u, branch-misses:u, cache-references:u, cache-misses:u; ein Lauf je Variante.",
           "variants": {}}
    for v in VERSIONS:
        exe = ROOT / "build" / v / BENCH
        cmd = ["perf", "stat", "-x,", "-e", ",".join(EVENTS), "--", str(exe)] + list(args)
        fh = open(ROOT / stdin_file, "rb") if stdin_file else subprocess.DEVNULL
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(cmd, stdin=fh, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=60)
        finally:
            if stdin_file:
                fh.close()
        elapsed = time.perf_counter() - t0
        counts = {}
        for line in proc.stderr.splitlines():
            parts = line.strip().split(",")
            if len(parts) >= 3 and parts[2] in EVENTS:
                try:
                    counts[parts[2]] = int(parts[0].replace(" ", ""))
                except ValueError:
                    pass
        entry = {"elapsed_s": elapsed, "counts": counts}
        ins = counts.get("instructions:u")
        cyc = counts.get("cycles:u")
        br = counts.get("branches:u")
        bm = counts.get("branch-misses:u")
        cr = counts.get("cache-references:u")
        cm = counts.get("cache-misses:u")
        entry.update({
            "ipc": ins / cyc if ins and cyc else None,
            "branch_miss_pct": bm / br * 100.0 if bm is not None and br else None,
            "cache_miss_pct": cm / cr * 100.0 if cm is not None and cr else None,
            "cpi": cyc / ins if ins and cyc else None,
        })
        out["variants"][v] = entry
        print(f"{v:14s} rc={proc.returncode} ins={(ins or 0)/1e9:7.2f}G cyc={(cyc or 0)/1e9:7.2f}G ipc={entry['ipc'] or 0:5.2f} bm%={entry['branch_miss_pct'] or 0:5.2f} cm%={entry['cache_miss_pct'] or 0:5.2f}", flush=True)
        OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("geschrieben:", OUT)

if __name__ == "__main__":
    main()
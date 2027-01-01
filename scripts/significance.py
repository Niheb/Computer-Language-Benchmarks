#!/usr/bin/env python3
"""Bootstrap-Konfidenzintervalle fuer den Speedup goose -> goose_opt."""
import argparse
import json
import random
from pathlib import Path
import bench_common

ROOT = Path(__file__).resolve().parents[1]
BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]


def boot_ratio(a, b, nboot=2000, seed=12345):
    if not a or not b:
        return None, None
    rng = random.Random(seed)
    ratios = []
    na, nb = len(a), len(b)
    for _ in range(nboot):
        ma = sum(a[rng.randrange(na)] for _ in range(na)) / na
        mb = sum(b[rng.randrange(nb)] for _ in range(nb)) / nb
        ratios.append(ma / mb)
    ratios.sort()
    return ratios[int(0.025 * nboot)], ratios[int(0.975 * nboot) - 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", default="goose")
    ap.add_argument("--new", default="goose_opt")
    ap.add_argument("--results", default="bench_results_python_js_opt.json")
    ap.add_argument("--out", default="goose_significance.json")
    ap.add_argument("--adoc", default="goose_significance_table.adoc")
    args = ap.parse_args()
    d = json.loads((ROOT / "data" / args.results).read_text())
    rows = []
    for b in BENCH:
        a = d["timings"][args.old][b]
        c = d["timings"][args.new][b]
        ma = sum(a) / len(a)
        mc = sum(c) / len(c)
        speedup = ma / mc
        lo, hi = boot_ratio(a, c)
        rows.append({"benchmark": b, "old_mean_s": ma, "new_mean_s": mc,
                     "speedup": speedup, "ci95_low": lo, "ci95_high": hi,
                     "n_old": len(a), "n_new": len(c),
                     "significant": bool(lo is not None and (lo > 1.0 or hi < 1.0))})
    (ROOT / "data" / args.out).write_text(json.dumps({"old": args.old, "new": args.new, "rows": rows}, indent=2) + "\n")
    lines = ['[options="header",cols="2,1,1,1,2,1"]', "|===",
             "| Benchmark | Goose [s] | Goose opt [s] | Speedup | 95-%-Bootstrap-CI | Signifikant"]
    for r in rows:
        ci = f"[{r['ci95_low']:.2f}×, {r['ci95_high']:.2f}×]" if r["ci95_low"] is not None else "–"
        lines.append(f"| {r['benchmark']} | {r['old_mean_s']:.4f} | {r['new_mean_s']:.4f} | "
                     f"{r['speedup']:.2f}× | {ci} | {'ja' if r['significant'] else 'nein'}")
    lines.append("|===")
    (ROOT / "docs" / args.adoc).write_text("\n".join(lines) + "\n")
    print("geschrieben:", args.out, args.adoc)
    for r in rows:
        print(f"{r['benchmark']:13s} {r['speedup']:7.2f}x [{r['ci95_low']:.2f}, {r['ci95_high']:.2f}] sig={r['significant']}")


if __name__ == "__main__":
    main()

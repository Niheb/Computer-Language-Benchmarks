#!/usr/bin/env python3
"""Vergleicht zwei Ergebnis-JSONs je Variante und Benchmark.

Nutzt Bootstrap-Konfidenzintervalle fuer die Mittelwertdifferenz und markiert
Regressionen ausserhalb des 95-%-Intervalls oberhalb einer prozentualen Schwelle.
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

import bench_common

ROOT = Path(__file__).resolve().parents[1]


def bootstrap_diff(a, b, n_boot=1000, seed=12345):
    """95-%-Bootstrap-CI fuer mean(b) - mean(a)."""
    if not a or not b:
        return None, None
    import random
    rng = random.Random(seed)
    diffs = []
    na, nb = len(a), len(b)
    for _ in range(n_boot):
        ma = sum(a[rng.randrange(na)] for _ in range(na)) / na
        mb = sum(b[rng.randrange(nb)] for _ in range(nb)) / nb
        diffs.append(mb - ma)
    diffs.sort()
    return diffs[int(0.025 * n_boot)], diffs[int(0.975 * n_boot) - 1]


def compare(old, new, metric, threshold):
    rows = []
    if metric == "timings":
        key = "timings"
        old_raw, new_raw = old.get("timings", {}), new.get("timings", {})
        to_val = lambda xs: xs
        old_means = old.get("means", {}).get("timings", {})
        new_means = new.get("means", {}).get("timings", {})
    else:
        key = "rss_kb"
        old_raw, new_raw = old.get("rss_kb", {}), new.get("rss_kb", {})
        to_val = lambda xs: [x / 1024.0 for x in xs]
        old_means = old.get("means", {}).get("rss_mib", {})
        new_means = new.get("means", {}).get("rss_mib", {})
    for v in sorted(set(old_raw) & set(new_raw), key=lambda x: (new.get("versions", []).index(x) if x in new.get("versions", []) else 999, x)):
        for b in sorted(set(old_raw[v]) & set(new_raw[v]), key=lambda x: x):
            a = to_val(old_raw[v][b])
            c = to_val(new_raw[v][b])
            if not a or not c:
                continue
            ma = old_means.get(v, {}).get(b, sum(a) / len(a))
            mc = new_means.get(v, {}).get(b, sum(c) / len(c))
            diff = mc - ma
            pct = diff / ma * 100.0 if ma else 0.0
            lo, hi = bootstrap_diff(a, c)
            status = "neutral"
            if lo is not None and hi is not None:
                if lo > 0 and pct > threshold:
                    status = "regression"
                elif hi < 0 and abs(pct) > threshold:
                    status = "improvement"
            rows.append({"variant": v, "benchmark": b, "old": ma, "new": mc,
                         "diff": diff, "pct": pct, "ci_low": lo, "ci_high": hi,
                         "status": status})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--metric", choices=["timings", "rss_mib", "both"], default="timings")
    ap.add_argument("--threshold", type=float, default=5.0, help="Prozent-Schwelle")
    ap.add_argument("--out", default=None)
    ap.add_argument("--fail-on-regression", action="store_true")
    args = ap.parse_args()
    old = json.loads(Path(args.old).read_text())
    new = json.loads(Path(args.new).read_text())
    metrics = ["timings", "rss_mib"] if args.metric == "both" else [args.metric]
    lines = [f"# Vergleich: {args.old} → {args.new}", ""]
    regressions = []
    for metric in metrics:
        rows = compare(old, new, metric, args.threshold)
        label = "Laufzeit [s]" if metric == "timings" else "Peak RSS/PSS [MiB]"
        lines += [f"## {label}", "",
                  "| Variante | Benchmark | alt | neu | Δ | Δ % | 95-%-CI Δ | Status |",
                  "|---|---|---:|---:|---:|---:|---|---|"]
        for r in sorted(rows, key=lambda x: (x["status"] != "regression", x["status"] != "improvement", -abs(x["pct"]))):
            ci = "–" if r["ci_low"] is None else f"[{r['ci_low']:+.4f}, {r['ci_high']:+.4f}]"
            fmt = ".4f" if metric == "timings" else ".1f"
            lines.append(f"| {r['variant']} | {r['benchmark']} | {r['old']:{fmt}} | {r['new']:{fmt}} | "
                         f"{r['diff']:+{fmt}} | {r['pct']:+.1f} % | {ci} | **{r['status']}** |")
            if r["status"] == "regression":
                regressions.append(r)
        lines.append("")
        n_imp = sum(1 for r in rows if r["status"] == "improvement")
        n_reg = sum(1 for r in rows if r["status"] == "regression")
        lines.append(f"Summe: {n_imp} Verbesserungen, {n_reg} Regressionen (Schwelle {args.threshold:g} %, außerhalb 95-%-CI).")
        lines.append("")
    text = "\n".join(lines)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)
    if args.fail_on_regression and regressions:
        sys.exit(1)


if __name__ == "__main__":
    main()

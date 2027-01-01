#!/usr/bin/env python3
"""Berechnet Zusatzmetriken aus den vorhandenen Messdaten:

- Parallelitaetseffizienz: Summe CPU-Zeit / Summe Wall-Clock-Zeit je Variante
  (CPU-Zeit = User + System; >1 bedeutet echte Parallelitaet).
- Stabilitaet: Streuung (max/min) und Konfidenzintervallbreiten je Variante.
- Signifikanz der Optimierung: Bootstrap-95-%-CI des Speedups optimiert/unoptimiert
  je Sprache und Benchmark (2000 Resamples, gleiche Methode wie significance.py).

Ausgabe: extra_metrics.json
"""
import json
import math
import random
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
VERSIONS = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt",
            "blood_orig", "blood", "goose", "goose_opt", "go", "go_opt",
            "csharp", "csharp_opt", "python_jit", "python_opt",
            "javascript", "javascript_opt"]
LANG_PAIRS = [
    ("Rust", "rust", "rust_opt"),
    ("C++", "cpp", "cpp_opt"),
    ("C", "c", "c_opt"),
    ("Blood", "blood_orig", "blood"),
    ("C#", "csharp", "csharp_opt"),
    ("Go", "go", "go_opt"),
    ("Goose", "goose", "goose_opt"),
    ("JavaScript", "javascript", "javascript_opt"),
    ("Python", "python_jit", "python_opt"),
]


def load_data():
    main = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())
    orig = json.loads((ROOT / "data" / "blood_orig_0030_results.json").read_text())
    for key in ("timings", "rss_kb", "cpu_user_s", "cpu_sys_s"):
        main[key]["blood_orig"] = orig[key]["blood_orig"]
    for key in ("timings", "rss_mib"):
        main["means"][key]["blood_orig"] = orig["means"][key]["blood_orig"]
    main.setdefault("stats", {})
    for key in ("timings", "rss_mib"):
        main["stats"].setdefault(key, {})["blood_orig"] = orig["stats"][key]["blood_orig"]
    main.setdefault("code_lines", {})["blood_orig"] = orig["code_lines"]["blood_orig"]
    return main


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def boot_ratio(a, b, nboot=2000, seed=12345):
    if not a or not b:
        return None, None
    rng = random.Random(seed)
    na, nb = len(a), len(b)
    ratios = []
    for _ in range(nboot):
        ma = sum(a[rng.randrange(na)] for _ in range(na)) / na
        mb = sum(b[rng.randrange(nb)] for _ in range(nb)) / nb
        ratios.append(ma / mb)
    ratios.sort()
    return ratios[int(0.025 * nboot)], ratios[int(0.975 * nboot) - 1]


def main():
    d = load_data()

    # --- Parallelitaet: aus separater binarytrees-Messung (parallelism.json) ---
    parall = {}
    pfile = ROOT / "data" / "parallelism.json"
    if pfile.exists():
        pdata = json.loads(pfile.read_text())
        parall = pdata

    # --- Stabilitaet ---
    stability = {}
    for v in VERSIONS:
        spreads, ci_rel, boot_rel, ns = [], [], [], []
        for b in BENCH:
            st = d.get("stats", {}).get("timings", {}).get(v, {}).get(b)
            if not st:
                continue
            if st.get("relative_spread"):
                spreads.append(st["relative_spread"])
            m = st.get("mean") or 0.0
            if m > 0:
                ci_rel.append((st["ci95_high"] - st["ci95_low"]) / 2.0 / m * 100.0)
                if st.get("bootstrap_ci95_low") is not None:
                    boot_rel.append((st["bootstrap_ci95_high"] - st["bootstrap_ci95_low"]) / 2.0 / m * 100.0)
            if st.get("n"):
                ns.append(st["n"])
        if not spreads:
            continue
        stability[v] = {
            "median_spread": statistics.median(spreads),
            "max_spread": max(spreads),
            "median_ci95_pct": statistics.median(ci_rel) if ci_rel else None,
            "median_bootstrap_ci95_pct": statistics.median(boot_rel) if boot_rel else None,
            "runs_total": sum(ns),
            "benchmarks_over_1_25": sum(1 for x in spreads if x > 1.25),
        }

    # --- Signifikanz der Optimierung ---
    sig = []
    for name, old, new in LANG_PAIRS:
        rows = []
        speeds = []
        count_faster = count_slower = count_ns = 0
        for b in BENCH:
            a = d["timings"][old][b]
            c = d["timings"][new][b]
            ma, mc = mean(a), mean(c)
            sp = ma / mc
            lo, hi = boot_ratio(a, c)
            if lo is not None and lo > 1.0:
                verdict = "schneller"
                count_faster += 1
            elif hi is not None and hi < 1.0:
                verdict = "langsamer"
                count_slower += 1
            else:
                verdict = "nicht signifikant"
                count_ns += 1
            speeds.append(sp)
            rows.append({
                "benchmark": b, "old": old, "new": new,
                "old_mean_s": ma, "new_mean_s": mc, "speedup": sp,
                "ci95_low": lo, "ci95_high": hi, "verdict": verdict,
            })
        lines = ['[options="header",cols="2,1,1,1,2,1"]', "|===",
                 "| Benchmark | Alt [s] | Neu [s] | Speedup | 95-%-Bootstrap-CI | Signifikant"]
        for r in rows:
            ci = f"[{r['ci95_low']:.2f}×, {r['ci95_high']:.2f}×]" if r["ci95_low"] is not None else "–"
            lines.append(f"| {r['benchmark']} | {r['old_mean_s']:.4f} | {r['new_mean_s']:.4f} | "
                         f"{r['speedup']:.2f}× | {ci} | {r['verdict']}")
        lines.append("|===")
        sig.append({
            "language": name, "old": old, "new": new,
            "geo_speedup": math.exp(sum(math.log(x) for x in speeds) / len(speeds)),
            "faster": count_faster, "slower": count_slower, "not_significant": count_ns,
            "rows": rows,
        })

    out = {
        "note": "Berechnet aus bench_results_python_js_opt.json und blood_orig_0030_results.json.",
        "benchmarks": BENCH,
        "parallelism": parall,
        "stability": stability,
        "significance": sig,
    }
    (ROOT / "data" / "extra_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("geschrieben: extra_metrics.json")
    print("Parallelitaet (Top 8):")
    pv = parall.get("variants", {}) if isinstance(parall, dict) else {}
    for v, r in sorted(pv.items(), key=lambda kv: -kv[1]["median_ratio"])[:8]:
        print(f"  {v:13s} wall={r['median_wall_s']:8.3f}s cpu={r['median_cpu_s']:9.3f}s ratio={r['median_ratio']:.2f}")
    print("Stabilitaet (Top 8 stabilste):")
    for v, r in sorted(stability.items(), key=lambda kv: kv[1]["median_spread"])[:8]:
        print(f"  {v:13s} med_spread={r['median_spread']:.3f} max={r['max_spread']:.3f} ci={r['median_ci95_pct']:.2f}% boot={r['median_bootstrap_ci95_pct']:.2f}%")
    print("Signifikanz:")
    for r in sig:
        print(f"  {r['language']:10s} geo={r['geo_speedup']:.2f}x faster={r['faster']} slower={r['slower']} ns={r['not_significant']}")


if __name__ == "__main__":
    main()

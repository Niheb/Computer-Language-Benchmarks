#!/usr/bin/env python3
"""Erzeugt pareto.svg: Laufzeit vs. Output-Tokens vs. Compilezeit der optimierten Fassungen."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
PAIRS = [
    ("Rust", "rust_opt", "#f58518"),
    ("Blood", "blood_opt", "#e45756"),
    ("C#", "csharp_opt", "#bcbd22"),
    ("C", "c_opt", "#7f9bb8"),
    ("C++", "cpp_opt", "#b279a2"),
    ("Go", "go_opt", "#54a24b"),
    ("Goose", "goose_opt", "#6a3d9a"),
    ("JavaScript", "javascript_opt", "#e0a83a"),
    ("Python", "python_opt", "#1f7a73"),
]
# Textposition in Datenkoordinaten: (tokens, laufzeit, ha, va)
LABEL_POS = {
    "Goose":      (10150, 8.8,  "left",   "center"),
    "Go":         (12600, 6.2,  "center", "bottom"),
    "C#":         (14750, 6.9,  "center", "bottom"),
    "Rust":       (16950, 5.3,  "center", "bottom"),
    "Blood":      (18600, 9.2,  "right",  "center"),
    "C":          (19950, 2.15, "center", "center"),
    "C++":        (21250, 5.6,  "left",   "center"),
    "JavaScript": (17100, 14.5, "left",   "center"),
    "Python":     (15700, 331.0,"left",   "center"),
}

d = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())
tokens = json.loads((ROOT / "data" / "output_tokens.json").read_text())["variants"]
compile_times = json.loads((ROOT / "data" / "compile_times.json").read_text())["variants"]

rows = []
for name, opt, color in PAIRS:
    toks = tokens[opt]["total"]
    time_s = sum(d["means"]["timings"][opt][b] for b in BENCH)
    ct = compile_times.get(opt, {}).get("median")
    rows.append({"name": name, "opt": opt, "tokens": toks, "time": time_s, "compile": ct, "color": color})

# Pareto-Front: minimiere Tokens und Laufzeit
frontier = []
best_time = float("inf")
for r in sorted(rows, key=lambda x: x["tokens"]):
    if r["time"] < best_time:
        frontier.append(r)
        best_time = r["time"]

fig, ax = plt.subplots(figsize=(10.8, 6.6), dpi=150)
fig.patch.set_facecolor("white")
ax.set_facecolor("#f8fafc")
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.grid(True, which="major", color="#dbe2ea", linewidth=0.8, zorder=0)
ax.grid(True, which="minor", axis="y", color="#edf1f6", linewidth=0.5, zorder=0)

ax.plot([r["tokens"] for r in frontier], [r["time"] for r in frontier], "--",
        color="#334155", linewidth=1.5, alpha=0.85, zorder=1,
        label="Pareto-Front (min. Tokens, min. Laufzeit)")

sizes = [52 + 12 * (r["compile"] ** 0.5) if r["compile"] is not None else 55 for r in rows]
for r, sz in zip(rows, sizes):
    ax.scatter(r["tokens"], r["time"], s=sz, color=r["color"], alpha=0.80,
               edgecolors="#1f2937", linewidths=0.8, zorder=3)
    tx, ty, ha, va = LABEL_POS[r["name"]]
    ct_txt = " · n. komp." if r["compile"] is None else ""
    txt = f"{r['name']}\n{r['tokens']/1000:.1f}k Tok · {r['time']:.2f}s{ct_txt}"
    ax.annotate(txt, (r["tokens"], r["time"]), xytext=(tx, ty), textcoords="data",
                ha=ha, va=va, fontsize=8.2, color="#0f172a", zorder=5,
                arrowprops=dict(arrowstyle="-", color="#64748b", linewidth=0.8, shrinkA=0, shrinkB=4),
                bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#e2e8f0", lw=0.6, alpha=0.92))

ax.set_yscale("log")
ax.set_ylim(1.75, 720)
ax.set_yticks([2, 3, 10, 30, 100, 300])
ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:g} s"))
ax.yaxis.set_minor_formatter(FuncFormatter(lambda y, _: ""))
ax.set_xlim(9400, 22500)
ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x/1000:.0f}k"))
ax.set_xlabel("Output-Tokens (tiktoken o200k_base, Summe über 10 Programme)", fontsize=10, color="#1f2937")
ax.set_ylabel("Summe Ø-Laufzeit [s], logarithmisch", fontsize=10, color="#1f2937")
ax.set_title("Pareto: Laufzeit × Output-Tokens × Compilezeit (optimierte Fassungen)",
             fontsize=12.5, fontweight="bold", color="#0f172a", pad=30)
ax.text(0.5, 1.016,
        "Blasengröße = Compilezeit optimiert in s (kleine Blase: nicht kompiliert) · Zahlen: Tokens · Summe Ø-Laufzeit",
        transform=ax.transAxes, ha="center", va="bottom", fontsize=8.0, color="#5d6d7e")
ax.legend(loc="upper right", fontsize=8, frameon=True, facecolor="white", edgecolor="#cbd5e1")
for tick in ax.get_xticklabels() + ax.get_yticklabels():
    tick.set_color("#334155")
fig.tight_layout()
fig.savefig(ROOT / "figures" / "pareto.svg", format="svg", bbox_inches="tight")
print("pareto.svg geschrieben; Pareto-Front:", [r["name"] for r in frontier])

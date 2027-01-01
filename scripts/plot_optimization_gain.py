#!/usr/bin/env python3
"""Erzeugt optimization_gain.svg: Speedup optimiert/unoptimiert je Benchmark und Sprache."""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build_results_site as site

BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
PAIRS = [("Rust", "rust", "rust_opt"), ("Blood", "blood_orig", "blood"), ("C#", "csharp", "csharp_opt"),
         ("C", "c", "c_opt"), ("C++", "cpp", "cpp_opt"), ("Go", "go", "go_opt"),
         ("Goose", "goose", "goose_opt"), ("JavaScript", "javascript", "javascript_opt"),
         ("Python", "python_jit", "python_opt")]
series = site.load_series(); d = series[-1]["data"]
vals = []
for _name, u, o in PAIRS:
    col = []
    for b in BENCH:
        tu = d["means"]["timings"][u][b]
        to = d["means"]["timings"][o][b]
        col.append(tu / to if to > 0 else 0.0)
    vals.append(col)
# transpose -> rows benchmarks, cols languages
mat = [[vals[j][i] for j in range(len(PAIRS))] for i in range(len(BENCH))]

fig, ax = plt.subplots(figsize=(10.8, 6.4), dpi=150)
fig.patch.set_facecolor("white")
im = ax.imshow(mat, aspect="auto", cmap="YlGn", norm=LogNorm(vmin=max(0.8, min(min(r) for r in mat)), vmax=max(max(r) for r in mat)))
ax.set_xticks(range(len(PAIRS)))
ax.set_xticklabels([p[0] for p in PAIRS], rotation=0, fontsize=9)
ax.set_yticks(range(len(BENCH)))
ax.set_yticklabels(BENCH, fontsize=9)
ax.set_title("Optimierungsgewinn je Benchmark (Speedup optimiert / unoptimiert)", fontsize=12.5, fontweight="bold", color="#0f172a", pad=12)
for i in range(len(BENCH)):
    for j in range(len(PAIRS)):
        v = mat[i][j]
        txt = f"{v:.2f}×" if v < 10 else f"{v:.0f}×"
        color = "white" if v > 20 else "#0f172a"
        ax.text(j, i, txt, ha="center", va="center", fontsize=7.6, color=color)
cbar = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
cbar.set_label("Speedup (log-Skala)", fontsize=8.5)
cbar.ax.tick_params(labelsize=7.5)
fig.text(0.5, 0.01, "Werte > 1× = optimierte Fassung schneller; berechnet aus den Ø-Laufzeiten der Messreihe 14 (Blood unoptimiert aus blood_orig_0030_results.json).",
         ha="center", fontsize=7.8, color="#5d6d7e")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(ROOT / "figures" / "optimization_gain.svg", format="svg", bbox_inches="tight")
print("optimization_gain.svg geschrieben")
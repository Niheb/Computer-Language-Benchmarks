#!/usr/bin/env python3
"""Erzeugt compiler_comparison.svg und compiler_table.adoc."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "data" / "compiler_comparison.json").read_text())
BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
PAIRS = [("c", "c_clang", "C Original: Clang/GCC"), ("c_opt", "c_clang_opt", "C optimiert: Clang/GCC")]
COLORS = {"c": "#4c78a8", "c_clang": "#8fb3d9", "c_opt": "#e45756", "c_clang_opt": "#f4b6b4"}


def ratio(gcc, clang, b):
    return data["means"]["timings"][clang][b] / data["means"]["timings"][gcc][b]


def plot():
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    x = np.arange(len(BENCH))
    w = 0.38
    for i, (g, cl, label) in enumerate(PAIRS):
        vals = [ratio(g, cl, b) for b in BENCH]
        ax.bar(x + (i - 0.5) * w, vals, w, label=label, color=[COLORS[cl]] * len(BENCH))
    ax.axhline(1.0, color="#222", linewidth=1)
    ax.set_xticks(x)
    ax.set_xticklabels(BENCH, rotation=25, ha="right", fontsize=9)
    ax.set_ylabel("Laufzeit Clang / GCC (log)")
    ax.set_yscale("log")
    ax.set_title("Compilervergleich GCC 16.2.1 vs. Clang 23.1.7 (<1 = Clang schneller)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "compiler_comparison.svg", metadata={"Date": None})
    plt.close(fig)


def table():
    lines = ["[options=\"header\",cols=\"2,1,1,1,1,1,1\"]", "|===",
             "| Benchmark | C Original GCC [s] | C Original Clang [s] | Clang/GCC | C opt. GCC [s] | C opt. Clang [s] | Clang/GCC"]
    for b in BENCH:
        lines.append(
            f"| {b} | {data['means']['timings']['c'][b]:.4f} | {data['means']['timings']['c_clang'][b]:.4f} | "
            f"{ratio('c', 'c_clang', b):.2f}× | {data['means']['timings']['c_opt'][b]:.4f} | "
            f"{data['means']['timings']['c_clang_opt'][b]:.4f} | {ratio('c_opt', 'c_clang_opt', b):.2f}×")
    lines.append("|===")
    (ROOT / "docs" / "compiler_table.adoc").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    plot()
    table()
    print("compiler_comparison.svg und compiler_table.adoc geschrieben")

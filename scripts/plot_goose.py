#!/usr/bin/env python3
"""Erzeugt goose_compiler_comparison.svg und goose_compiler_table.adoc."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "data" / "goose_compiler_comparison.json").read_text())
BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]


def m(v, b):
    return data["means"]["timings"][v][b]


def plot():
    x = np.arange(len(BENCH))
    w = 0.38
    src = [m("goose", b) / m("goose_opt_gcc", b) for b in BENCH]
    comp = [m("goose_opt_gcc", b) / m("goose_opt", b) for b in BENCH]
    fig, ax = plt.subplots(figsize=(10.5, 5.0))
    ax.bar(x - w / 2, src, w, label="Quellcode-Optimierung (goose / goose_opt GCC)", color="#a05195")
    ax.bar(x + w / 2, comp, w, label="Compiler-Effekt (goose_opt GCC / goose_opt Clang)", color="#6a3d9a")
    ax.axhline(1.0, color="#222", linewidth=1)
    ax.set_xticks(x)
    ax.set_xticklabels(BENCH, rotation=25, ha="right", fontsize=9)
    ax.set_yscale("log")
    ax.set_ylabel("Speedup-Faktor (>1 = schneller)")
    ax.set_title("Goose: Quellcode- vs. Compileroptimierung")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "goose_compiler_comparison.svg", metadata={"Date": None})
    plt.close(fig)


def table():
    lines = ['[options="header",cols="2,1,1,1,1,1"]', "|===",
             "| Benchmark | Goose [s] | Goose opt GCC [s] | Goose opt Clang [s] | Quelle GCC/Goose | Compiler Clang/GCC"]
    for b in BENCH:
        lines.append(
            f"| {b} | {m('goose', b):.4f} | {m('goose_opt_gcc', b):.4f} | {m('goose_opt', b):.4f} | "
            f"{m('goose', b) / m('goose_opt_gcc', b):.2f}× | {m('goose_opt_gcc', b) / m('goose_opt', b):.2f}×")
    lines.append("|===")
    (ROOT / "docs" / "goose_compiler_table.adoc").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    plot()
    table()
    print("goose_compiler_comparison.svg und goose_compiler_table.adoc geschrieben")

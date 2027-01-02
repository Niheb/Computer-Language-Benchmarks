#!/usr/bin/env python3
"""Erzeugt scaling_native.svg, scaling_runtime.svg und scaling_table.adoc aus scaling_results.json."""
import json
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "data" / "scaling_results.json").read_text())
BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
SHOW = ["c_opt", "cpp_opt", "rust_opt", "blood_opt", "goose", "goose_opt", "csharp_opt", "python_jit", "python_opt", "javascript_opt"]
COLORS = {"c_opt": "#4c78a8", "cpp_opt": "#b279a2", "rust_opt": "#f58518", "blood_opt": "#e45756",
          "goose": "#a05195", "goose_opt": "#6a3d9a",
          "csharp_opt": "#bcbd22", "python_jit": "#4f9d9a", "python_opt": "#1f7a73",
          "javascript_opt": "#b8791a"}
LABELS = {"c_opt": "C optimiert", "cpp_opt": "C++ optimiert", "rust_opt": "Rust optimiert",
          "blood_opt": "Blood optimiert", "goose": "Goose", "goose_opt": "Goose optimiert",
          "csharp_opt": "C# optimiert", "python_jit": "Python JIT",
          "python_opt": "Python optimiert", "javascript_opt": "JavaScript optimiert"}


def mean_pt(pt, v):
    xs = pt["timings"].get(v) or []
    return statistics.mean(xs) if xs else None


RUNTIME = {"python_jit", "python_opt", "javascript", "javascript_opt"}


def plot_time(show, suffix, filename):
    fig, axes = plt.subplots(5, 2, figsize=(11.5, 18.0))
    axes = axes.ravel()
    for ax, b in zip(axes, BENCH):
        bench = data["benchmarks"].get(b)
        if not bench:
            ax.set_visible(False)
            continue
        sizes = [pt["size"] for pt in bench["points"]]
        for v in show:
            ys = [mean_pt(pt, v) for pt in bench["points"]]
            if any(y is None for y in ys):
                continue
            ax.plot(sizes, ys, marker="o", markersize=3.5, linewidth=1.6,
                    color=COLORS[v], label=LABELS[v])
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(b, fontsize=10.5, fontweight="bold")
        ax.set_xlabel("Eingabegröße (log)", fontsize=8)
        ax.set_ylabel("Ø Laufzeit [s] (log)", fontsize=8)
        ax.tick_params(labelsize=7.5)
        ax.grid(True, which="both", alpha=0.25)
    handles, labels = [], []
    for ax in axes:
        handles, labels = ax.get_legend_handles_labels()
        if handles:
            break
    ncol = min(5, max(1, len(handles)))
    fig.legend(handles, labels, loc="lower center", ncol=ncol, fontsize=8.0, frameon=False)
    fig.suptitle("Skalierung der Laufzeit über Eingabegrößen" + suffix + " (Mittel aus "
                 f"{data.get('runs', '?')} Läufen, logarithmische Achsen)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0.055, 1, 0.965])
    fig.savefig(ROOT / "figures" / filename, metadata={"Date": None})
    fig.savefig("/tmp/opencode/" + filename.replace(".svg", ".png"), dpi=110)
    plt.close(fig)


def table_adoc():
    lines = ["[options=\"header\",cols=\"2,2,1,1,1,1,1,1,1,1,1,1\"]", "|===",
             "| Benchmark | Größen | " + " | ".join(LABELS[v] + " groß [s]" for v in SHOW)]
    for b in BENCH:
        bench = data["benchmarks"].get(b)
        if not bench:
            continue
        sizes = bench["sizes"]
        cells = []
        for v in SHOW:
            val = mean_pt(bench["points"][-1], v)
            cells.append("–" if val is None else f"{val:.4f}")
        lines.append(f"| {b} | {sizes[0]}–{sizes[-1]} | " + " | ".join(cells))
    lines.append("|===")
    (ROOT / "docs" / "scaling_table.adoc").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    plot_time([v for v in SHOW if v not in RUNTIME], " – Native/kompilierte Sprachen", "scaling_native.svg")
    plot_time([v for v in SHOW if v in RUNTIME], " – Runtime/JIT-Sprachen (Python, JavaScript)", "scaling_runtime.svg")
    table_adoc()
    print("scaling_native.svg, scaling_runtime.svg und scaling_table.adoc geschrieben")

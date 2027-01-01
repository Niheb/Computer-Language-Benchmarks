#!/usr/bin/env python3
"""Heatmap der Codezeilen (ohne Leerzeilen) je Benchmark und Variante.

Datenquelle: code_lines des Gesamtstands (bench_results_python_js_opt.json).
Ausgabe: code_lines.svg (fuer den Bericht) und /tmp/opencode/code_lines.png (Kontrolle).
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())
baseline = json.loads((ROOT / "data" / "bench_results_baseline.json").read_text())
lines = data["code_lines"]
lines["blood_orig"] = baseline["code_lines"]["blood"]
BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
VARIANTS = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt",
            "blood_orig", "blood", "goose", "goose_opt", "go", "go_opt", "csharp", "csharp_opt",
            "python_jit", "python_opt", "javascript", "javascript_opt"]
LABELS = {
    "c": "C Original", "c_opt": "C optimiert",
    "cpp": "C++ Original", "cpp_opt": "C++ optimiert",
    "rust": "Rust Original", "rust_opt": "Rust optimiert",
    "go": "Go Original", "go_opt": "Go optimiert",
    "blood": "Blood optimiert", "blood_orig": "Blood",
    "goose": "Goose", "goose_opt": "Goose optimiert",
    "csharp": "C# Original", "csharp_opt": "C# optimiert",
    "python_jit": "Python Original", "python_opt": "Python optimiert",
    "javascript": "JavaScript Original", "javascript_opt": "JavaScript optimiert",
}

max_val = max(lines[v][b] for v in VARIANTS for b in BENCH)
totals = {v: sum(lines[v][b] for b in BENCH) for v in VARIANTS}
max_tot = max(totals.values())
norm = Normalize(vmin=0, vmax=max_val)
cmap = plt.get_cmap("Blues")

fig, ax = plt.subplots(figsize=(13.0, 7.4))
fig.subplots_adjust(left=0.12, right=0.965, top=0.84, bottom=0.12)

for i, b in enumerate(BENCH):
    y = len(BENCH) - 1 - i
    ax.text(-0.65, y, b, ha="right", va="center", fontsize=9.5, color="#1b2733")
    for j, v in enumerate(VARIANTS):
        val = lines[v][b]
        t = val / max_val
        color = cmap(0.12 + 0.76 * t)
        ax.add_patch(plt.Rectangle((j - 0.5, y - 0.5), 1, 1, facecolor=color,
                                   edgecolor="white", linewidth=1.0))
        ax.text(j, y, str(val), ha="center", va="center", fontsize=8.2,
                color="white" if t > 0.55 else "#1b2733")

# Summenzeile
sy = -1.25
ax.text(-0.65, sy, "Summe", ha="right", va="center", fontsize=9.5,
        fontweight="bold", color="#1b2733")
for j, v in enumerate(VARIANTS):
    val = totals[v]
    t = val / max_tot
    color = cmap(0.12 + 0.76 * t * 0.85)
    ax.add_patch(plt.Rectangle((j - 0.5, sy - 0.4), 1, 0.8, facecolor=color,
                               edgecolor="white", linewidth=1.0))
    ax.text(j, sy, str(val), ha="center", va="center", fontsize=8.8,
            fontweight="bold", color="white" if t * 0.85 > 0.55 else "#1b2733")

for j, v in enumerate(VARIANTS):
    ax.text(j - 0.42, len(BENCH) - 0.62, LABELS[v], rotation=40, ha="left",
            va="bottom", fontsize=8.0, color="#1b2733", rotation_mode="anchor")

ax.set_xlim(-0.5, len(VARIANTS) + 0.25)
ax.set_ylim(sy - 0.6, len(BENCH) + 0.7)
ax.axis("off")

ax.set_title("Codezeilen je Lösung (ohne Leerzeilen)", fontsize=13, fontweight="bold",
             color="#1b2733", pad=58)
ax.text(0.5, 1.035, "Nicht-leere Zeilen der Programmquelle je Benchmark und Variante; "
        "Summenzeile mit eigener Skala",
        transform=ax.transAxes, ha="center", va="bottom", fontsize=8.8, color="#5d6d7e")

# Farbskala fuer die Benchmark-Zellen
cax = fig.add_axes([0.12, 0.055, 0.24, 0.018])
cb = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=cax, orientation="horizontal")
cb.set_ticks([0, max_val])
cb.ax.tick_params(labelsize=8, length=2)
cb.outline.set_linewidth(0.6)
fig.text(0.39, 0.064, f"Farbskala Benchmark-Zellen (0 bis {max_val}); "
         f"Summenzeile: eigene Skala (0 bis {max_tot})",
         fontsize=8.2, color="#5d6d7e", va="center")

fig.savefig(ROOT / "figures" / "code_lines.svg", metadata={"Date": None})
fig.savefig("/tmp/opencode/code_lines.png", dpi=120)
plt.close(fig)
print("code_lines.svg geschrieben; max", max_val, "maxTot", max_tot)

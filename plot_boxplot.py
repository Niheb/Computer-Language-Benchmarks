#!/usr/bin/env python3
"""Boxplots der Laufzeiten, getrennt nach unoptimierten und optimierten Fassungen.
Je Benchmark zaehlt der Faktor zur schnellsten Variante derselben Gruppe."""
import json
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

ROOT = Path(__file__).resolve().parent
data = json.loads((ROOT / "bench_results_python_js_opt.json").read_text())
# Unoptimierte Blood-Fassung aus der Ausgangsmessung fuer den unoptimierten Boxplot.
baseline = json.loads((ROOT / "bench_results_baseline.json").read_text())
data["timings"]["blood_orig"] = baseline["timings"]["blood"]

LABELS = {"c": "C\nOriginal", "c_opt": "C\noptimiert", "rust": "Rust\nOriginal",
          "rust_opt": "Rust\noptimiert", "blood": "Blood\noptimiert",
          "go": "Go\nOriginal", "cpp": "C++\nOriginal",
          "go_opt": "Go\noptimiert", "cpp_opt": "C++\noptimiert",
          "csharp": "C#\nOriginal", "csharp_opt": "C#\noptimiert", "blood_orig": "Blood",
          "goose": "Goose\nOriginal", "goose_opt": "Goose\noptimiert",
          "python_jit": "Python\nJIT", "javascript": "JavaScript\nNode.js",
          "python_opt": "Python\noptimiert", "javascript_opt": "JavaScript\noptimiert"}
COLORS = {"c": "#c9d4e3", "c_opt": "#4c78a8", "rust": "#f6d3b3",
          "rust_opt": "#f58518", "blood": "#e45756", "go": "#c5e3c0",
          "cpp": "#e3cfe0", "go_opt": "#54a24b", "cpp_opt": "#b279a2",
          "csharp": "#e8e8a0", "csharp_opt": "#bcbd22", "blood_orig": "#f4b6b4",
          "goose": "#a05195", "goose_opt": "#6a3d9a",
          "python_jit": "#4f9d9a", "javascript": "#e0a83a",
          "python_opt": "#1f7a73", "javascript_opt": "#b8791a"}
NAMES = list(data["timings"]["c"])


def factors(versions, baseline_versions=None):
    all_vs = list(versions)
    if baseline_versions:
        all_vs += [v for v in baseline_versions if v not in all_vs]
    mean = {v: {n: statistics.mean(data["timings"][v][n]) for n in NAMES} for v in all_vs}
    base = baseline_versions if baseline_versions else versions
    best = {n: min(mean[v][n] for v in base) for n in NAMES}
    return {v: [mean[v][n] / best[n] for n in NAMES] for v in versions}


def panel(ax, versions, label_from, ticks, baseline_versions=None):
    values = factors(versions, baseline_versions)
    boxes = ax.boxplot([values[v] for v in versions], patch_artist=True, showfliers=False,
                       widths=0.5, whis=1.5, medianprops={"color": "black", "linewidth": 1.8})
    for box, v in zip(boxes["boxes"], versions):
        box.set_facecolor(COLORS[v])
        box.set_alpha(0.8)
    for pos, v in enumerate(versions, start=1):
        # Punkte nebeneinander versetzen, Namen nur bei auffaelligen Werten.
        placed = []
        labelled = []
        for value, name in sorted(zip(values[v], NAMES)):
            near = sum(1 for p in placed if abs(p - value) / value < 0.025)
            placed.append(value)
            x = pos - 0.2 + 0.08 * (near % 6)
            ax.plot(x, value, "o", color="#222222", markersize=3.5, zorder=3)
            if value >= label_from:
                # Dicht beieinander liegende Namen nach oben versetzen.
                dy = -3
                if labelled and value / labelled[-1][0] < 1.035:
                    dy = labelled[-1][1] + 8
                labelled.append((value, dy))
                ax.annotate(name, (x, value), xytext=(7, dy), textcoords="offset points",
                            fontsize=7, zorder=4)
    ax.set_yscale("log")
    ax.set_ylim(min(ticks) * 0.92, max(ticks))
    ax.yaxis.set_major_locator(FixedLocator(ticks))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:g}×"))
    ax.set_xticks(range(1, len(versions) + 1),
                  [f"{LABELS[v]}\nMedian {statistics.median(values[v]):.2f}×" for v in versions])
    ax.tick_params(axis="x", labelsize=8)
    ax.set_xlim(0.4, len(versions) + 0.6)
    ax.grid(axis="y", alpha=0.3)


def make(versions, title, ylabel, filename, label_from, ticks, baseline_versions=None):
    fig, ax = plt.subplots(figsize=(9.5, 6.3))
    panel(ax, versions, label_from, ticks, baseline_versions)
    ax.set_title(title, fontsize=11)
    ax.set_ylabel(ylabel)
    fig.tight_layout()
    fig.savefig(ROOT / filename, metadata={"Date": None})
    fig.savefig("/tmp/opencode/" + filename.replace(".svg", ".png"), dpi=110)
    plt.close(fig)
    for v in versions:
        f = factors(versions, baseline_versions)[v]
        q1, q2, q3 = statistics.quantiles(f, n=4, method="inclusive")
        geo = statistics.geometric_mean(f)
        print(filename, v, *(f"{x:.2f}" for x in (min(f), q1, q2, q3, max(f), geo)))


UNOPTIMIZED = ["c", "cpp", "rust", "blood_orig", "goose", "go", "csharp", "python_jit", "javascript"]
OPTIMIZED = ["c_opt", "cpp_opt", "rust_opt", "blood", "goose_opt", "go_opt", "csharp_opt", "python_opt", "javascript_opt"]
def log_ticks(values, ratio=1.5):
    top = max(values)
    cand = [1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 48, 64,
            96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048]
    ticks = [1]
    for t in cand[1:]:
        if t >= ticks[-1] * ratio:
            ticks.append(t)
    while ticks[-1] < top:
        ticks.append(ticks[-1] * 2)
    return ticks


RUNTIME_UNOPT = ["python_jit", "javascript"]
NATIVE_UNOPT = ["c", "cpp", "rust", "blood_orig", "goose", "go", "csharp"]
RUNTIME_OPT = ["python_opt", "javascript_opt"]
NATIVE_OPT = ["c_opt", "cpp_opt", "rust_opt", "blood", "goose_opt", "go_opt", "csharp_opt"]

un_f = factors(UNOPTIMIZED)
make(UNOPTIMIZED, "Laufzeitunterschiede: unoptimierte Fassungen",
     "Laufzeit im Verhältnis zur schnellsten unoptimierten Variante (logarithmisch) – alle Sprachen",
     "boxplot_unoptimiert.svg", 10.0, log_ticks([x for f in un_f.values() for x in f]))
opt_f = factors(OPTIMIZED, UNOPTIMIZED)
make(OPTIMIZED, "Laufzeitunterschiede: optimierte Fassungen (relativ zur schnellsten unoptimierten)",
     "Laufzeit im Verhältnis zur schnellsten unoptimierten Fassung je Benchmark (logarithmisch) – alle Sprachen",
     "boxplot_optimiert.svg", 10.0,
     [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500],
     UNOPTIMIZED)

for group, versions, base, suffix in (
        ("native", NATIVE_UNOPT, None, "Native/kompilierte Sprachen"),
        ("runtime", RUNTIME_UNOPT, None, "Runtime/JIT-Sprachen (Python, JavaScript)")):
    f = factors(versions, base)
    make(versions, f"Laufzeitunterschiede: unoptimierte Fassungen – {suffix}",
         "Laufzeit im Verhältnis zur schnellsten unoptimierten Variante der Gruppe (logarithmisch)",
         f"boxplot_unoptimiert_{group}.svg", 10.0, log_ticks([x for v in f.values() for x in v]))
for group, versions, base, suffix in (
        ("native", NATIVE_OPT, NATIVE_UNOPT, "Native/kompilierte Sprachen"),
        ("runtime", RUNTIME_OPT, RUNTIME_UNOPT, "Runtime/JIT-Sprachen (Python, JavaScript)")):
    f = factors(versions, base)
    make(versions, f"Laufzeitunterschiede: optimierte Fassungen – {suffix}",
         "Laufzeit im Verhältnis zur schnellsten unoptimierten Fassung der Gruppe (logarithmisch)",
         f"boxplot_optimiert_{group}.svg", 10.0,
         [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500],
         base)

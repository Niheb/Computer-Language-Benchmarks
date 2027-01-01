#!/usr/bin/env python3
"""Erzeugt parallel_scaling_<test>.svg fuer alle Tests aus parallel_scaling.json."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
data = json.loads((ROOT / "parallel_scaling.json").read_text())
tests = data.get("tests") or list(data.get("benchmarks", {}).keys())
NAMES = {
    "rust_opt": ("Rust optimiert", "#f58518"),
    "blood": ("Blood optimiert", "#e45756"),
    "csharp_opt": ("C# optimiert", "#bcbd22"),
    "c_opt": ("C optimiert", "#7f9bb8"),
    "cpp_opt": ("C++ optimiert", "#b279a2"),
    "go_opt": ("Go optimiert", "#54a24b"),
    "goose_opt": ("Goose optimiert", "#6a3d9a"),
}


def plot_test(test):
    entry = data["benchmarks"][test]
    levels = data.get("threads", [1, 2, 4, 6, 12])
    variants = entry.get("variants", {})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.4), dpi=150)
    fig.patch.set_facecolor("white")
    for ax in (ax1, ax2):
        ax.set_facecolor("#f8fafc")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(True, color="#dbe2ea", linewidth=0.8)
        ax.set_xticks(levels)
        ax.set_xticklabels([str(n) for n in levels])
        ax.set_xlabel("logische CPUs / Threads (taskset + Thread-Limit)", fontsize=9.5, color="#1f2937")
        for tick in ax.get_xticklabels() + ax.get_yticklabels():
            tick.set_color("#334155")
    ax1.plot(levels, levels, "--", color="#64748b", linewidth=1.2, label="ideal linear")
    for v, (name, color) in NAMES.items():
        if v not in variants:
            continue
        vals = variants[v]
        sp = [vals[str(n)]["speedup"] for n in levels]
        eff = [vals[str(n)]["efficiency_pct"] for n in levels]
        ax1.plot(levels, sp, "-o", color=color, linewidth=1.7, markersize=4.5, label=name)
        ax2.plot(levels, eff, "-o", color=color, linewidth=1.7, markersize=4.5, label=name)
    ax1.set_ylabel("Speedup gegenüber 1 CPU", fontsize=9.5, color="#1f2937")
    ax1.set_title("Speedup", fontsize=10.5, fontweight="bold", color="#0f172a")
    ax1.set_ylim(0, max(7.0, max(levels) * 1.05))
    ax2.set_ylabel("Parallele Effizienz = Speedup / Threads [%]", fontsize=9.5, color="#1f2937")
    ax2.set_title("Effizienz", fontsize=10.5, fontweight="bold", color="#0f172a")
    ax2.set_ylim(0, 105)
    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=8.2, frameon=True,
               facecolor="white", edgecolor="#cbd5e1", bbox_to_anchor=(0.5, -0.02))
    args = " ".join(map(str, entry.get("args") or []))
    fig.suptitle(f"Multicore-Skalierung: {test} {args} (optimierte Fassungen)", fontsize=12.5,
                 fontweight="bold", color="#0f172a", y=0.98)
    fig.text(0.5, 0.905,
             "AMD Ryzen 5 5500: 6 physische Kerne (CPUs 0–5), 12 logische Threads inkl. SMT (CPUs 0–11) · Median aus 2 Läufen",
             ha="center", fontsize=8.2, color="#5d6d7e")
    fig.tight_layout(rect=(0, 0.08, 1, 0.90))
    out = ROOT / f"parallel_scaling_{test}.svg"
    fig.savefig(out, format="svg", bbox_inches="tight")
    plt.close(fig)
    print("geschrieben:", out.name)


for t in tests:
    plot_test(t)
if "binarytrees" in tests:
    import shutil
    shutil.copy2(ROOT / "parallel_scaling_binarytrees.svg", ROOT / "parallel_scaling.svg")
#!/usr/bin/env python3
"""Erzeugt die statische Website results/ aus allen Messreihen (bench_results_*.json).

Ausgaben:
  results/index.html
  results/serie-NN-<slug>.html
  results/assets/style.css
  results/assets/charts.js      (Renderer, Kopie von site_charts.js)
  results/assets/site-data.js   (Messdaten fuer die Diagramme)
  results/assets/data/*.json    (Kopien der Rohdaten)
"""
import datetime
import html
import hashlib
import json
import bench_common
import math
import shutil
import statistics
from pathlib import Path

import code_lines
import extended_site

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
DATA = OUT / "assets" / "data"

VARIANTS = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt",
            "blood", "goose", "goose_opt", "go", "go_opt", "csharp", "csharp_opt",
            "python_jit", "python_opt", "javascript", "javascript_opt"]
SITE_ORDER = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt",
              "blood_orig", "blood", "goose", "goose_opt", "go", "go_opt", "csharp", "csharp_opt",
              "python_jit", "python_opt", "javascript", "javascript_opt"]
ORIGINALS = {"c", "cpp", "rust", "go", "csharp", "python_jit", "javascript", "goose"}
LABEL = {
    "c": "C Original", "c_opt": "C optimiert",
    "cpp": "C++ Original", "cpp_opt": "C++ optimiert",
    "rust": "Rust Original", "rust_opt": "Rust optimiert",
    "go": "Go Original", "go_opt": "Go optimiert",
    "blood": "Blood optimiert", "csharp": "C# Original", "csharp_opt": "C# optimiert",
    "python_jit": "Python 3.14 (JIT)", "python_opt": "Python 3.14 (JIT, optimiert)",
    "javascript": "JavaScript (Node.js)", "javascript_opt": "JavaScript (Node.js, optimiert)",
    "goose": "Goose 2026.6", "goose_opt": "Goose 2026.6 (optimiert)",
}
SHORT = {
    "c": "C orig", "c_opt": "C opt", "cpp": "C++ orig", "cpp_opt": "C++ opt",
    "rust": "Rust orig", "rust_opt": "Rust opt", "go": "Go orig", "go_opt": "Go opt",
    "blood": "Blood opt", "blood_orig": "Blood", "goose": "Goose", "goose_opt": "Goose opt",
    "csharp": "C# orig", "csharp_opt": "C# opt",
    "python_jit": "Python JIT", "python_opt": "Python opt",
    "javascript": "JavaScript", "javascript_opt": "JS opt",
}
LABEL_EN = {
    "c": "C original", "c_opt": "C optimized",
    "cpp": "C++ original", "cpp_opt": "C++ optimized",
    "rust": "Rust original", "rust_opt": "Rust optimized",
    "go": "Go original", "go_opt": "Go optimized",
    "blood": "Blood optimized", "csharp": "C# original", "csharp_opt": "C# optimized",
    "python_jit": "Python 3.14 (JIT)", "python_opt": "Python 3.14 (JIT, optimized)",
    "javascript": "JavaScript (Node.js)", "javascript_opt": "JavaScript (Node.js, optimized)",
    "goose": "Goose 2026.6", "goose_opt": "Goose 2026.6 (optimized)",
}
SHORT_EN = dict(SHORT)
COLORS = {
    "c": "#c9d4e3", "c_opt": "#4c78a8", "cpp": "#e3cfe0", "cpp_opt": "#b279a2",
    "rust": "#f6d3b3", "rust_opt": "#f58518", "go": "#c5e3c0", "go_opt": "#54a24b",
    "blood": "#e45756", "csharp": "#e8e8a0", "csharp_opt": "#bcbd22",
    "python_jit": "#4f9d9a", "python_opt": "#1f7a73",
    "javascript": "#e0a83a", "javascript_opt": "#b8791a",
    "goose": "#a05195", "goose_opt": "#6a3d9a",
}
BOX_LABEL = {"c": "C\nOriginal", "c_opt": "C\noptimiert", "cpp": "C++\nOriginal",
             "cpp_opt": "C++\noptimiert", "rust": "Rust\nOriginal", "rust_opt": "Rust\noptimiert",
             "go": "Go\nOriginal", "go_opt": "Go\noptimiert", "blood": "Blood\noptimiert",
             "csharp": "C#\nOriginal", "csharp_opt": "C#\noptimiert",
             "goose": "Goose\nOriginal", "goose_opt": "Goose\noptimiert"}

SERIES = [
    dict(num=1, slug="ausgangsmessung", file="bench_results_baseline.json",
         short="Ausgang", title="Ausgangsmessung (vor Optimierung)",
         desc="Erste gemeinsame Messreihe: Rust-Original und Blood vor jeder Optimierung. Sie dient als Bezug für die Blood-Runden. Die Quellen dieser unoptimierten Blood-Fassung liegen rekonstruiert in <code>sources/blood_orig/</code> (Herkunft und Prüfung: <code>sources/blood_orig/HERKUNFT.txt</code>)."),
    dict(num=2, slug="blood-runde-1", file="bench_results_opt1.json",
         short="Blood R1", title="Blood Runde 1",
         desc="Blood nach der ersten Optimierungsrunde (u. a. <code>@overflow(wrap)</code>, kompakte u32-Knoten, SIMD in <code>revcomp</code>), verglichen mit dem Rust-Original."),
    dict(num=3, slug="blood-runde-2", file="bench_results_opt2.json",
         short="Blood R2", title="Blood Runde 2",
         desc="Zweiter Optimierungsdurchgang der Blood-Programme, weiterhin gegen das Rust-Original gemessen. <code>bench_results.json</code> ist eine byteweise identische Kopie dieser Datei."),
    dict(num=4, slug="rust-optimierung", file="bench_results_rustopt.json",
         short="Rust-Opt", title="Optimierung der Rust-Programme",
         desc="Rust-Optimierung (u. a. <code>lto = &quot;fat&quot;</code>, <code>panic = &quot;abort&quot;</code>) im direkten Vergleich mit dem Rust-Original und Blood (Stand Runde 2)."),
    dict(num=5, slug="fairer-endvergleich", file="bench_results_fair.json",
         short="Fair", title="Fairer Endvergleich: Rust optimiert vs. Blood Runde 3",
         desc="Blood Runde 3 übernimmt die Rust-Technik (<code>fasta</code>, <code>spectralnorm</code>, <code>revcomp</code>). Gemessen werden Rust-Original, optimiertes Rust und Blood Runde 3."),
    dict(num=6, slug="erweiterung-c", file="bench_results_all.json",
         short="+C", title="Erweiterung: unoptimiertes C",
         desc="Zusätzlich wird das C-Original (GCC 16.2.1) mitgemessen; Vergleich mit Rust-Original, optimiertem Rust und Blood."),
    dict(num=7, slug="c-optimierung", file="bench_results_copt.json",
         short="C-Opt", title="Optimierung der C-Programme",
         desc="Das optimierte C (<code>sources/c_opt/</code>, u. a. mit <code>-flto</code>) kommt hinzu; alle fünf Varianten in einer gemeinsamen Messreihe."),
    dict(num=8, slug="c-vorsprung-uebertragen", file="bench_results_final.json",
         short="C-Übertrag", title="Übertragung der C-Vorsprünge",
         desc="Die Vorsprünge von C bei <code>binarytrees</code> und <code>fannkuchredux</code> werden auf Rust und Blood übertragen; danach gemeinsame Messung von C, C optimiert, Rust, Rust optimiert und Blood."),
    dict(num=9, slug="erweiterung-go-cpp", file="bench_results_go_cpp.json",
         short="+Go/C++", title="Erweiterung: Go und C++ (unoptimiert)",
         desc="Die schnellsten Go- und C++-Programme des Benchmarks Game werden zusätzlich unoptimiert mitgemessen."),
    dict(num=10, slug="go-cpp-optimierung", file="bench_results_alle_opt.json",
         short="Go/C++-Opt", title="Optimierung der Go- und C++-Programme",
         desc="Optimierte Go- (<code>sources/go_opt/</code>) und C++-Fassungen (<code>sources/cpp_opt/</code>) kommen hinzu; Messreihe mit neun Varianten (ohne C#)."),
    dict(num=11, slug="erweiterung-csharp", file="bench_results_csharp.json",
         short="+C#", title="Erweiterung: C# (unoptimiert)",
         desc="Die C#-Programme (Native AOT, .NET 10) werden unoptimiert mitgemessen; zehn Varianten in einer Messreihe."),
    dict(num=12, slug="csharp-optimierung", file="bench_results_csharp_opt.json",
         short="C#-Opt", title="Optimierung der C#-Programme – Gesamtstand",
         desc="Die optimierten C#-Fassungen (<code>sources/csharp_opt/</code>) vervollständigen die Messreihe. Zwischenstand mit elf Varianten."),
    dict(num=13, slug="erweiterung-python-javascript", file="bench_results_python_js.json",
         short="+Python/JS", title="Erweiterung: Python (mit JIT) und JavaScript (Node.js)",
         desc="Python 3.14 mit aktiviertem experimentellem JIT (<code>PYTHON_JIT=1</code>, Quellen in <code>sources/python/</code>) und JavaScript mit Node.js (Quellen in <code>sources/javascript/</code>, <code>mpzjs</code> für <code>pidigits</code>) kommen als unveränderte Benchmarks-Game-Programme hinzu. Zwischenstand mit 13 Varianten."),
    dict(num=14, slug="python-javascript-optimierung", file="bench_results_python_js_opt.json",
         short="Py/JS opt", title="Optimierung der Python- und JavaScript-Programme – Gesamtstand",
         desc="Die optimierten Fassungen <code>sources/python_opt/</code> und <code>sources/javascript_opt/</code> kommen hinzu. Unveränderte Tests wurden aus Messreihe 13 übernommen (inkrementelle Messung mit <code>bench_cache.py</code>); nach Profiling wurden <code>sources/csharp_opt/mandelbrot</code>, <code>fasta</code> und <code>knucleotide</code> in C, C++, Rust, Go, C#, Blood, JavaScript und Python überarbeitet und neu gemessen. Aktueller Gesamtstand mit 17 Varianten (inkl. Goose und Goose optimiert) und Grundlage der beiden getrennten Boxplots."),
]
SERIES_EN = {
    1: ("Initial measurement (before optimization)", "Initial"),
    2: ("Blood round 1", "Blood R1"),
    3: ("Blood round 2", "Blood R2"),
    4: ("Optimization of the Rust programs", "Rust opt"),
    5: ("Fair final comparison: optimized Rust vs. Blood round 3", "Fair"),
    6: ("Extension: unoptimized C", "+C"),
    7: ("Optimization of the C programs", "C opt"),
    8: ("Transferring the C advantages", "C transfer"),
    9: ("Extension: Go and C++ (unoptimized)", "+Go/C++"),
    10: ("Optimization of the Go and C++ programs", "Go/C++ opt"),
    11: ("Extension: C# (unoptimized)", "+C#"),
    12: ("Optimization of the C# programs – overall status", "C# opt"),
    13: ("Extension: Python (with JIT) and JavaScript (Node.js)", "+Python/JS"),
    14: ("Optimization of the Python and JavaScript programs – overall status", "Py/JS opt"),
}

def _en_box_text(s):
    if not isinstance(s, str):
        return s
    return (s.replace("Laufzeitunterschiede: unoptimierte Fassungen", "Runtime differences: unoptimized versions")
             .replace("Laufzeitunterschiede: optimierte Fassungen (relativ zur schnellsten unoptimierten)", "Runtime differences: optimized versions (relative to the fastest unoptimized)")
             .replace("Laufzeitunterschiede: schnellste Fassung je Sprache (relativ zur schnellsten unoptimierten)", "Runtime differences: fastest version per language (relative to the fastest unoptimized)")
             .replace("Laufzeit im Verhältnis zur schnellsten unoptimierten Variante (logarithmisch)", "Runtime relative to the fastest unoptimized variant (logarithmic)")
             .replace("Laufzeit im Verhältnis zur schnellsten unoptimierten Fassung je Benchmark (logarithmisch)", "Runtime relative to the fastest unoptimized version per benchmark (logarithmic)")
             .replace("Laufzeit im Verhältnis zur schnellsten unoptimierten Fassung (logarithmisch)", "Runtime relative to the fastest unoptimized version (logarithmic)")
             .replace("beste Fassung", "best version")
             .replace("optimiert", "optimized")
             .replace("unoptimiert", "unoptimized"))


BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
RUNTIME_VARIANTS = {"python_jit", "python_opt", "javascript", "javascript_opt"}

def _load_json(name, default=None):
    path = ROOT / "data" / name
    if path.exists():
        try:
            return json.loads(path.read_text())
        except Exception:
            return default
    return default

SCALING = _load_json("scaling_results.json")
COMPILER = _load_json("compiler_comparison.json")
MANIFEST = _load_json("measurement_manifest.json")
MATRIX = _load_json("optimization_matrix.json", {})
GOOSE_COMPILER = _load_json("goose_compiler_comparison.json")
GOOSE_SIG = _load_json("goose_significance.json")
COMPILE_TIMES = _load_json("compile_times.json", {})
OUTPUT_TOKENS = _load_json("output_tokens.json", {})
EXTRA_METRICS = _load_json("extra_metrics.json", {})
PARALLELISM = _load_json("parallelism.json", {})
PARALLEL_SCALING = _load_json("parallel_scaling.json", {})
ENERGY = _load_json("energy_results.json", {})
INSIGHTS = _load_json("insights.json", {})

BASELINE = json.loads((ROOT / "data" / "bench_results_baseline.json").read_text())
BLOOD_ORIG_CURRENT_FILE = "blood_orig_0030_results.json"
BLOOD_ORIG_CURRENT = _load_json(BLOOD_ORIG_CURRENT_FILE)
if not (BLOOD_ORIG_CURRENT and "blood_orig" in BLOOD_ORIG_CURRENT.get("means", {}).get("timings", {})):
    BLOOD_ORIG_CURRENT = None
if BLOOD_ORIG_CURRENT:
    BLOOD_ORIG = {
        "file": BLOOD_ORIG_CURRENT_FILE,
        "timings": BLOOD_ORIG_CURRENT["means"]["timings"]["blood_orig"],
        "rss_mib": BLOOD_ORIG_CURRENT["means"]["rss_mib"]["blood_orig"],
        "timings_runs": BLOOD_ORIG_CURRENT["timings"]["blood_orig"],
        "rss_runs_mib": {b: [kb / 1024.0 for kb in BLOOD_ORIG_CURRENT["rss_kb"]["blood_orig"][b]] for b in BENCH},
        "code_lines": BLOOD_ORIG_CURRENT["code_lines"]["blood_orig"],
    }
else:
    BLOOD_ORIG = {
        "file": "bench_results_baseline.json",
        "timings": BASELINE["means"]["timings"]["blood"],
        "rss_mib": BASELINE["means"]["rss_mib"]["blood"],
        "timings_runs": BASELINE["timings"]["blood"],
        "rss_runs_mib": {b: [kb / 1024.0 for kb in BASELINE["rss_kb"]["blood"][b]] for b in BENCH},
        "code_lines": BASELINE["code_lines"]["blood"],
    }
LABEL["blood_orig"] = "Blood"
COLORS["blood_orig"] = "#f4b6b4"

CODE_LINES = code_lines.compute()["variants"]

CSS = """
:root {
  --bg:#f3f5f7;
  --bg-soft:#eef2f5;
  --panel:#ffffff;
  --ink:#15232f;
  --text:#15232f;
  --muted:#5e6f7e;
  --line:#dde4ea;
  --line-soft:#e9eef2;
  --line-strong:#c7d2dc;
  --accent:#0e6f78;
  --accent-2:#155e9c;
  --accent-dark:#0d2b3e;
  --accent-soft:#e6f2f3;
  --best:#0b6b3a;
  --code:#eef2f6;
  --warn-bg:#fff9ea;
  --warn-line:#ecd8a4;
  --shadow-sm:0 1px 2px rgba(15,35,50,.06), 0 1px 3px rgba(15,35,50,.04);
  --shadow-md:0 6px 18px rgba(15,35,50,.09);
  --radius:10px;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; scroll-padding-top: 1rem; -webkit-text-size-adjust: 100%; }
body { margin:0; font-family:"Inter","Source Sans 3",ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
       color:var(--ink); background:var(--bg); line-height:1.6; font-size:16px;
       -webkit-font-smoothing:antialiased; text-rendering:optimizeLegibility; }
::selection { background:rgba(14,111,120,.18); }
a { color:var(--accent); text-decoration:none; text-underline-offset:2px; }
a:hover { color:var(--accent-2); text-decoration:underline; }
:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
code { background:var(--code); color:#19394c; padding:.08em .34em; border-radius:4px; font-size:.88em;
       font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace; }
pre code { background:transparent; padding:0; }

/* Header / navigation */
header.site { background:radial-gradient(1100px 420px at 88% -20%,rgba(57,178,188,.32),transparent 62%),
             linear-gradient(135deg,#0b2233 0%,#103449 56%,#0c4a55 100%);
             color:#fff; padding:1.85rem 0 1.55rem; border-bottom:3px solid #2b9aa3;
             box-shadow:0 3px 18px rgba(10,30,45,.18); }
header.site .wrap { display:flex; flex-direction:column; gap:.4rem; position:relative; }
header.site .kicker { text-transform:uppercase; letter-spacing:.14em; font-size:.71rem; font-weight:600; color:#9fd8dd; }
header.site h1 { margin:0; font-size:clamp(1.6rem,2.4vw,2.15rem); font-weight:700; line-height:1.2; letter-spacing:-.02em; }
header.site p { margin:0; color:rgba(255,255,255,.84); max-width:78ch; font-size:.96rem; }
header.site code { background:rgba(255,255,255,.14); color:#fff; border:1px solid rgba(255,255,255,.18); }
header.site nav { margin-top:.95rem; display:flex; flex-wrap:wrap; gap:.4rem .45rem; font-size:.82rem; }
header.site nav a { color:rgba(255,255,255,.93); background:rgba(255,255,255,.075); border:1px solid rgba(255,255,255,.15);
                    border-radius:999px; padding:.24rem .68rem; font-weight:500; transition:background .15s,border-color .15s; }
header.site nav a:hover { text-decoration:none; background:rgba(255,255,255,.17); border-color:rgba(255,255,255,.32); color:#fff; }

/* Layout & typography */
.wrap { max-width:1400px; margin:0 auto; padding:0 1.75rem; }
main.wrap { padding-top:2rem; padding-bottom:3.5rem; }
section { margin:2.5rem 0; scroll-margin-top:1rem; }
h2 { font-size:1.42rem; font-weight:700; letter-spacing:-.015em; line-height:1.25; margin:0 0 1rem;
     color:var(--accent-dark); padding:.05rem 0 .45rem .75rem; border-left:4px solid var(--accent);
     border-bottom:1px solid var(--line); }
h3 { font-size:1.08rem; font-weight:650; letter-spacing:-.005em; margin:1.8rem 0 .6rem; color:var(--accent-dark); }
h4 { font-size:.95rem; font-weight:700; margin:1.25rem 0 .45rem; color:#18394a; }
p { margin:.55rem 0 .85rem; }
ul, ol { margin:.5rem 0 .9rem; padding-left:1.35rem; }
li { margin:.18rem 0; }
p.lead { font-size:1.04rem; color:#2b3a46; }
.muted { color:var(--muted); }
.small { font-size:.84rem; }

/* Cards */
.cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:1rem; margin:1.15rem 0; }
.card { background:var(--panel); border:1px solid var(--line); border-top:3px solid var(--accent);
        border-radius:var(--radius); padding:1rem 1.1rem .95rem; box-shadow:var(--shadow-sm);
        transition:box-shadow .15s,transform .15s; }
.card:hover { box-shadow:var(--shadow-md); transform:translateY(-1px); }
.card .label { font-size:.7rem; text-transform:uppercase; letter-spacing:.09em; font-weight:700; color:var(--muted); }
.card .value { font-size:1.55rem; font-weight:700; letter-spacing:-.02em; margin:.2rem 0 .12rem;
               color:var(--accent-dark); font-variant-numeric:tabular-nums; }
.card .note { font-size:.82rem; color:var(--muted); background:transparent; border:0; padding:0; line-height:1.45; }

/* Series cards */
.series-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(310px,1fr)); gap:1rem; }
.series-card { display:flex; flex-direction:column; gap:.5rem; background:var(--panel); border:1px solid var(--line);
               border-radius:var(--radius); padding:1rem 1.1rem; box-shadow:var(--shadow-sm);
               transition:box-shadow .15s,transform .15s,border-color .15s; }
.series-card:hover { border-color:#b6ccd0; box-shadow:var(--shadow-md); transform:translateY(-1px); }
.series-card h3 { margin:0; font-size:.98rem; line-height:1.35; }
.series-card h3 a { color:var(--ink); }
.series-card h3 a:hover { color:var(--accent); }
.series-card .num { display:inline-block; background:var(--accent-soft); color:var(--accent); border:1px solid #b9dadd;
                    border-radius:6px; font-size:.72rem; font-weight:700; padding:.07rem .42rem; margin-right:.38rem;
                    vertical-align:.08em; font-variant-numeric:tabular-nums; }
.series-card p { margin:0; font-size:.86rem; color:var(--muted); line-height:1.55; }
.series-card .meta { border-top:1px solid var(--line-soft); padding-top:.55rem; margin-top:auto; font-size:.78rem;
                     color:var(--muted); line-height:1.5; }

/* Badges, chips, tags */
.badges { display:flex; flex-wrap:wrap; gap:.3rem; }
.badge { display:inline-flex; align-items:center; gap:.32rem; font-size:.73rem; background:#f8fafb; border:1px solid var(--line);
         border-radius:999px; padding:.08rem .5rem .08rem .35rem; white-space:nowrap; color:#334155; }
.dot { width:.66rem; height:.66rem; border-radius:50%; border:1px solid rgba(0,0,0,.22); display:inline-block; }
.chips { display:flex; flex-wrap:wrap; gap:.45rem; margin:.6rem 0 0; }
.chip { font-size:.78rem; background:var(--panel); border:1px solid var(--line); border-radius:999px;
        padding:.14rem .68rem; color:var(--muted); }
.tag { display:inline-block; font-size:.68rem; font-weight:600; padding:.05rem .4rem; border-radius:5px;
       margin-left:.3rem; vertical-align:middle; border:1px solid transparent; }
.tag-general { background:#e8f1fb; color:#245a8a; border-color:#c5d9ee; }
.tag-benchmark_specific { background:#fff2d9; color:#855600; border-color:#ecd29b; }
.tag-fallback { background:#fde9e9; color:#982c2c; border-color:#efb4b4; }
.tag-ref { background:#f1e8f8; color:#643a8e; border-color:#d8c0e7; }

/* Charts */
figure.chart, figure.chart.narrow { margin:1.1rem 0 1.6rem; background:var(--panel); border:1px solid var(--line);
  border-radius:var(--radius); padding:.85rem .9rem .65rem; box-shadow:var(--shadow-sm); width:auto; max-width:none; }
figure.chart img { display:block; width:100%; height:auto; }
figure.chart figcaption { font-size:.82rem; color:var(--muted); line-height:1.5; padding:.55rem .15rem 0;
  margin-top:.55rem; border-top:1px solid var(--line-soft); }
.chart-host { width:100%; }
.chart-host svg { display:block; width:100%; height:auto; font-family:"Inter",ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif; }
.chart-host svg text { user-select:none; }
.chart-tooltip { position:fixed; z-index:1000; pointer-events:none; opacity:0; transition:opacity .08s;
  background:#0d2233; color:#fff; padding:.5rem .7rem; border-radius:8px; font-size:.78rem; line-height:1.4;
  white-space:pre-line; max-width:360px; box-shadow:0 6px 20px rgba(0,0,0,.25); }
figure.chart .chart-host[data-chart="boxplot"] { max-width:none; margin:0; }
figure.chart .chart-host svg { max-height:74vh; }
figure.chart .chart-host[data-chart="scaling"] svg { max-height:none; }

/* Tables */
.table-wrap { overflow-x:auto; background:var(--panel); border:1px solid var(--line); border-radius:var(--radius);
              margin:.9rem 0 1.5rem; box-shadow:var(--shadow-sm); }
table { border-collapse:separate; border-spacing:0; width:100%; font-size:.84rem; font-variant-numeric:tabular-nums; }
th, td { padding:.45rem .65rem; border-bottom:1px solid #e8edf2; text-align:right; white-space:nowrap; }
th:first-child, td:first-child { text-align:left; position:sticky; left:0; background:var(--panel); z-index:1; }
thead th { background:#eef3f6; color:#18394a; font-size:.72rem; font-weight:700; text-transform:uppercase;
           letter-spacing:.045em; vertical-align:bottom; position:sticky; top:0; z-index:2;
           border-bottom:1px solid var(--line-strong); }
thead th:first-child { z-index:3; }
tbody tr:nth-child(even) td { background:#f8fafb; }
tbody tr:nth-child(even) td:first-child { background:#f8fafb; }
tbody tr:hover td { background:#eef7f8; }
tbody tr:hover td:first-child { background:#eef7f8; }
tbody tr:last-child td { border-bottom:none; }
td.best, th.best { font-weight:700; color:var(--best); }
td.num, th.num { text-align:right; }
th .dot { margin-right:.25rem; vertical-align:-.02em; }
th[data-sort-dir] { color:var(--accent); }
.fallback-cell { background:repeating-linear-gradient(135deg,rgba(228,87,86,.07) 0 5px,transparent 5px 10px); }
.dim-fallback .fallback-cell { opacity:.35; }
body.hide-ci .ci { display:none; }
.matrix-table td, .matrix-table th { text-align:center; }
.matrix-table td:first-child, .matrix-table th:first-child { text-align:left; }
.cat-o { color:#555; } .cat-a { color:#245a8a; font-weight:600; }
.cat-b { color:#855600; font-weight:600; } .cat-f { color:#982c2c; font-weight:600; }
.status-ok { color:#216e39; font-weight:600; }

/* Series navigation, notes, details, controls */
.series-nav { display:flex; justify-content:space-between; align-items:center; gap:1rem; flex-wrap:wrap;
              background:var(--panel); border:1px solid var(--line); border-radius:var(--radius);
              padding:.65rem .95rem; margin:.2rem 0 1.4rem; font-size:.86rem; box-shadow:var(--shadow-sm); }
.series-nav a { font-weight:500; }
.note { background:#eef6fb; border:1px solid #c9dfee; border-left:4px solid #3a8dbf; border-radius:8px;
        padding:.78rem .95rem; font-size:.88rem; color:#1e3a4f; line-height:1.55; }
.grid2 { display:grid; grid-template-columns:repeat(auto-fit,minmax(420px,1fr)); gap:1.1rem; align-items:start; }
details { background:var(--panel); border:1px solid var(--line); border-radius:var(--radius); padding:.7rem .95rem; margin:.9rem 0; }
details summary { cursor:pointer; font-weight:600; color:var(--accent-dark); }
details[open] summary { margin-bottom:.6rem; }
.toolbar { display:flex; flex-wrap:wrap; gap:.7rem 1rem; align-items:center; background:var(--panel);
  border:1px solid var(--line); border-radius:var(--radius); padding:.7rem .9rem; margin:.9rem 0 1.2rem; box-shadow:var(--shadow-sm); }
.toolbar label { font-size:.84rem; color:var(--text); display:flex; align-items:center; gap:.4rem; }
select, .toolbar select, .toolbar button { font:inherit; font-size:.84rem; padding:.34rem .6rem; border:1px solid var(--line-strong);
  border-radius:7px; background:#fff; color:var(--ink); cursor:pointer; transition:border-color .15s,box-shadow .15s; }
select:hover, .toolbar button:hover { border-color:var(--accent); }
select:focus, .toolbar button:focus { outline:none; border-color:var(--accent); box-shadow:0 0 0 3px rgba(14,111,120,.14); }
.toolbar button { font-weight:600; color:var(--accent-dark); background:#f8fafb; }
.parallel-picker label { font-size:.86rem; color:var(--ink); }
.chart-controls { display:flex; flex-wrap:wrap; gap:.6rem 1rem; align-items:center; margin:.5rem 0; font-size:.86rem; }
.chart-controls select { font:inherit; padding:.3rem .55rem; border:1px solid var(--line-strong); border-radius:7px; background:#fff; }

/* Footer */
footer.site { border-top:1px solid var(--line); padding:1.4rem 0 2.2rem; color:var(--muted); font-size:.8rem; }
footer.site code { font-size:.85em; }
.insight-list { margin:.6rem 0 1rem; padding-left:1.3rem; }
.insight-list li { margin:.35rem 0; }

/* Responsive & print */
@media (max-width:760px) {
  .wrap { padding:0 1rem; }
  header.site { padding:1.4rem 0 1.2rem; }
  header.site h1 { font-size:1.45rem; }
  header.site nav a { font-size:.78rem; padding:.2rem .55rem; }
  .grid2 { grid-template-columns:1fr; }
  .series-nav { flex-direction:column; align-items:flex-start; }
  figure.chart, .card, .series-card { border-radius:8px; }
  .table-wrap { border-radius:8px; }
}
@media print {
  @page { margin: 14mm; }
  header.site { background:#fff !important; color:#000; border-bottom:2px solid #000; box-shadow:none; }
  header.site nav, .series-nav, .lang-switch, #doc-lang-switch { display:none !important; }
  body { background:#fff; color:#000; }
  .wrap { max-width:none; padding:0; }
  figure.chart, .card, .series-card, .table-wrap, .note { box-shadow:none; }
}
"""

def series_stats(d):
    """Liefert stats aus dem JSON und ergaenzt fehlende Eintraege (z. B. Blood (unoptimiert)) aus den Rohwerten."""
    st = d.get("stats") or {}
    out = {"timings": {}, "rss_mib": {}}
    for kind in ("timings", "rss_mib"):
        for v, per in (st.get(kind) or {}).items():
            out[kind][v] = dict(per)
    for v in d.get("versions", []):
        for b in BENCH:
            ts = d.get("timings", {}).get(v, {}).get(b) or []
            rs = d.get("rss_kb", {}).get(v, {}).get(b) or []
            if ts and b not in out["timings"].get(v, {}):
                out["timings"].setdefault(v, {})[b] = bench_common.compute_stats(ts)
            if rs and b not in out["rss_mib"].get(v, {}):
                out["rss_mib"].setdefault(v, {})[b] = bench_common.compute_stats([x / 1024.0 for x in rs])
    return out


REF_VARIANTS = ["goose", "goose_opt"]


def load_series():
    baseline = json.loads((ROOT / "data" / "bench_results_baseline.json").read_text())
    latest_data = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())
    for s in SERIES:
        data = json.loads((ROOT / "data" / s["file"]).read_text())
        if s["file"] == "bench_results_baseline.json":
            for box in (data["timings"], data["rss_kb"], data["means"]["timings"],
                        data["means"]["rss_mib"], data.get("code_lines", {})):
                if "blood" in box:
                    box["blood_orig"] = box.pop("blood")
            data["versions"] = ["rust", "blood_orig"]
        if s["file"] == "bench_results_python_js_opt.json":
            if BLOOD_ORIG_CURRENT:
                bo = BLOOD_ORIG_CURRENT
                data["timings"]["blood_orig"] = bo["timings"]["blood_orig"]
                data["rss_kb"]["blood_orig"] = bo["rss_kb"]["blood_orig"]
                data["means"]["timings"]["blood_orig"] = bo["means"]["timings"]["blood_orig"]
                data["means"]["rss_mib"]["blood_orig"] = bo["means"]["rss_mib"]["blood_orig"]
                data["code_lines"]["blood_orig"] = bo["code_lines"]["blood_orig"]
                data.setdefault("stats", {}).setdefault("timings", {})["blood_orig"] = bo["stats"]["timings"]["blood_orig"]
                data["stats"].setdefault("rss_mib", {})["blood_orig"] = bo["stats"]["rss_mib"]["blood_orig"]
                data["output_sha256"] = dict(data.get("output_sha256", {}))
                data["output_sha256"]["blood_orig"] = bo.get("output_sha256", {}).get("blood_orig", {})
                data["output_verified"] = dict(data.get("output_verified", {}))
                data["output_verified"]["blood_orig"] = bo.get("output_verified", {}).get("blood_orig", {})
            else:
                data["timings"]["blood_orig"] = baseline["timings"]["blood"]
                data["rss_kb"]["blood_orig"] = baseline["rss_kb"]["blood"]
                data["means"]["timings"]["blood_orig"] = baseline["means"]["timings"]["blood"]
                data["means"]["rss_mib"]["blood_orig"] = baseline["means"]["rss_mib"]["blood"]
                data["code_lines"]["blood_orig"] = baseline["code_lines"]["blood"]
            data["versions"] = [v for v in SITE_ORDER if v in data["versions"] or v == "blood_orig"]
            data["ref_variants"] = []
        else:
            data["versions"] = [v for v in SITE_ORDER if v in data["versions"]]
            data.setdefault("code_lines", {})
            refs = [v for v in REF_VARIANTS if v in latest_data["versions"]]
            for v in refs:
                for key in ("timings", "rss_kb"):
                    data[key][v] = json.loads(json.dumps(latest_data[key][v]))
                for key in ("timings", "rss_mib"):
                    data["means"][key][v] = json.loads(json.dumps(latest_data["means"][key][v]))
                data["code_lines"][v] = dict(latest_data["code_lines"][v])
            data["ref_variants"] = refs
            data["versions"] = [v for v in SITE_ORDER if v in data["versions"] or v in refs]
        s["data"] = data
        s["date"] = datetime.datetime.fromtimestamp((ROOT / "data" / s["file"]).stat().st_mtime).strftime("%d.%m.%Y")
    return SERIES


def T(data, v, n):
    return data["means"]["timings"][v][n]


def R(data, v, n):
    return data["means"]["rss_mib"][v][n]


def geo(xs):
    return math.exp(sum(math.log(x) for x in xs) / len(xs))


def stats(data, versions=None):
    vs = versions if versions is not None else data["versions"]
    out = {}
    for v in vs:
        ts = [T(data, v, n) for n in BENCH]
        rs = [R(data, v, n) for n in BENCH]
        factors = [T(data, v, n) / min(T(data, w, n) for w in vs) for n in BENCH]
        out[v] = dict(tsum=sum(ts), rsum=sum(rs), geo=geo(factors), wins=sum(
            1 for n in BENCH if T(data, v, n) == min(T(data, w, n) for w in vs)))
    return out


def series_code_lines(data):
    """Codezeilen aus dem jeweiligen Ergebnis-JSON (Fallback: aktueller Quellstand)."""
    raw = data.get("code_lines") or {}
    out = {}
    for v in data["versions"]:
        per = raw.get(v) or CODE_LINES[v]["benchmarks"]
        vals = {b: int(per[b]) for b in BENCH if b in per}
        out[v] = {"benchmarks": vals, "total": sum(vals.values())}
    return out


def code_lines_table(vs, cl):
    head = "".join(th_variant(v) for v in vs)
    body = []
    for n in BENCH:
        cells = "".join(f'<td class="num{cell_class(v, n)}">{cl[v]["benchmarks"].get(n, "–")}</td>' for v in vs)
        body.append(f'<tr data-benchmark="{E(n)}" data-benchmark-category="{bench_category(n)}"><td>{bench_label(n)}</td>{cells}</tr>')
    totals = "".join(f'<td class="num"><strong>{cl[v]["total"]}</strong></td>' for v in vs)
    body.append(f'<tr><td><strong>Summe</strong></td>{totals}</tr>')
    return (f'<div class="table-wrap"><table><thead><tr><th>Benchmark</th>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')

def best_boxplot_data(d, blood_orig):
    groups = [
        ("c", "c", "c_opt", "C"),
        ("cpp", "cpp", "cpp_opt", "C++"),
        ("rust", "rust", "rust_opt", "Rust"),
        ("blood", "blood_orig", "blood", "Blood"),
        ("goose", "goose", "goose_opt", "Goose"),
        ("go", "go", "go_opt", "Go"),
        ("csharp", "csharp", "csharp_opt", "C#"),
        ("python", "python_jit", "python_opt", "Python"),
        ("javascript", "javascript", "javascript_opt", "JavaScript"),
    ]
    def time_of(v, b):
        if v == "blood_orig":
            return blood_orig["timings"][b]
        return T(d, v, b)
    versions = [g[0] for g in groups]
    names = [g[3] for g in groups]
    labels = [(g[3] + "\nOriginal") if g[1] == g[2] else (g[3] + "\nbeste Fassung") if g[0] == "blood" else (g[3] + "\nOriginal/opt.") for g in groups]
    colors = [COLORS[g[2]] for g in groups]
    factors = {v: {} for v in versions}
    times = {v: {} for v in versions}
    choice = {v: {} for v in versions}
    for b in BENCH:
        chosen = {}
        for key, orig, opt, name in groups:
            to, tn = time_of(orig, b), time_of(opt, b)
            if to <= tn:
                chosen[key] = (to, orig, "Original")
            else:
                chosen[key] = (tn, opt, "optimiert")
        # Gemeinsamer Bezug wie im unoptimierten Boxplot: schnellste
        # unoptimierte Fassung je Benchmark (1x); <1x ist schneller.
        unopt_best = min(time_of(orig, b) for key, orig, opt, name in groups)
        for key, orig, opt, name in groups:
            tval, variant, kind = chosen[key]
            vlabel = LABEL[variant]
            factors[key][b] = tval / unopt_best
            times[key][b] = tval
            kind_label = "unoptimiert" if variant == "blood_orig" else kind
            choice[key][b] = vlabel + " (" + kind_label + ")"
    return {
        "versions": versions, "names": names, "labels": labels, "colors": colors,
        "factors": factors, "times": times, "choice": choice,
        "title": "Laufzeitunterschiede: schnellste Fassung je Sprache (relativ zur schnellsten unoptimierten)",
        "ylabel": "Laufzeit im Verhältnis zur schnellsten unoptimierten Fassung je Benchmark (logarithmisch)",
        "labelFrom": 10.0,
        "ticks": [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500],
    }


# ---------- HTML ----------

E = html.escape


def bench_category(n):
    return "benchmark_specific" if n in ("fasta", "knucleotide") else "general"


def bench_label(n):
    cat = bench_category(n)
    txt = "benchmark-spezifisch" if cat == "benchmark_specific" else "allgemein"
    return f'{E(n)} <span class="tag tag-{cat}">{txt}</span>'


def cell_fallback(v, n):
    if not MATRIX:
        return False
    return MATRIX.get(n, {}).get(v) == "fallback"


def cell_class(v, n):
    return " fallback-cell" if cell_fallback(v, n) else ""


def short_hash(h):
    return (h or "unbekannt")[:12]



def blood_orig_stats(d):
    vs = d["versions"]
    ts = [BLOOD_ORIG["timings"][b] for b in BENCH]
    rs = [BLOOD_ORIG["rss_mib"][b] for b in BENCH]
    best = {b: min(T(d, v, b) for v in vs) for b in BENCH}
    factors = [BLOOD_ORIG["timings"][b] / best[b] for b in BENCH]
    wins = sum(1 for b in BENCH if BLOOD_ORIG["timings"][b] == best[b])
    return {"tsum": sum(ts), "rsum": sum(rs), "wins": wins,
            "geo": math.exp(sum(math.log(x) for x in factors) / len(factors)),
            "total_lines": sum(BLOOD_ORIG["code_lines"][b] for b in BENCH)}


def badge(v):
    return (f'<span class="badge"><span class="dot" style="background:{COLORS[v]}"></span>'
            f'{E(LABEL[v])}</span>')


def th_variant(v, extra=""):
    return (f'<th class="num{extra}"><span class="dot" style="background:{COLORS[v]}"></span>'
            f'{E(LABEL[v])}</th>')


def _asset_version(name):
    try:
        return hashlib.sha256((OUT / "assets" / name).read_bytes()).hexdigest()[:10]
    except Exception:
        return "0"


def page(title, body, prefix=""):
    css_v = _asset_version("style.css")
    data_v = _asset_version("site-data.js")
    js_v = _asset_version("charts.js")
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
<meta http-equiv="Pragma" content="no-cache">
<title>{E(title)} – Benchmark-Messreihen</title>
<link rel="stylesheet" href="{prefix}assets/style.css?v={css_v}">
</head>
<body>
{body}
<footer class="site"><div class="wrap">
Erzeugt von <code>build_results_site.py</code> aus den Rohdaten in <code>results/assets/data/</code>.
Messumgebung: AMD Ryzen 5 5500, Linux 7.4.0-6-cachyos x86_64.
</div></footer>
<script src="{prefix}assets/site-data.js?v={data_v}"></script>
<script src="{prefix}assets/charts.js?v={js_v}"></script>
</body>
</html>
"""


def site_header(kicker, title, subtitle, prefix=""):
    return f"""<header class="site"><div class="wrap">
<div class="kicker">{kicker}</div>
<h1>{title}</h1>
<p>{subtitle}</p>
<nav><a href="{prefix}index.html">Übersicht aller Messreihen</a>
<a href="{prefix}index.html#entwicklung">Entwicklung</a>
<a href="{prefix}index.html#gesamtstand">Gesamtstand</a>
<a href="{prefix}index.html#optimierungspotenzial">Optimierungspotenzial</a>
<a href="{prefix}index.html#compilezeiten">Compilezeiten</a>
<a href="{prefix}index.html#outputtokens">Output-Tokens</a>
<a href="{prefix}index.html#pareto">Pareto</a>
<a href="{prefix}index.html#parallelitaet">Parallelität</a>
<a href="{prefix}index.html#skalierung_threads">Skalierung</a>
<a href="{prefix}index.html#energie">Energie</a>
<a href="{prefix}index.html#stabilitaet">Stabilität</a>
<a href="{prefix}index.html#erweitert">Erweitert</a>
<a href="{prefix}index.html#codezeilen">Codezeilen</a>
<a href="{prefix}index.html#methodik">Methodik</a>
<a href="{prefix}index.html#quellen">Quellen</a>
<a href="{prefix}../docs/BENUTZERHANDBUCH.html">Benutzerhandbuch</a></nav>
</div></header>"""


COMPILERS = [
    ("GCC", "16.2.1 20261122", "alle C-Programme (Original und optimiert)"),
    ("g++", "16.2.1 20261122", "alle C++-Programme"),
    ("Go", "go 1.27.5 linux/amd64", "alle Go-Programme"),
    (".NET SDK", "11.0.101", "alle C#-Programme (Native AOT)"),
    ("rustc", "1.101.0 (4fe83d837, 2026-12-22), LLVM 23.1.7", "alle Rust-Programme"),
    ("Cargo", "1.101.0 (6b5fa4792, 2026-12-16)", "Bau der Rust-Programme"),
    ("Blood", "0.0.30 (#b47e811c, Store-Vintage #0a10e4f8)", "alle Blood-Programme (optimiert und unoptimiert)"),
    ("Goose", "v2026.6 (runtime 7dae532b125a); Clang 23.1.7 für goose_opt", "alle Goose-Programme (sources/goose/, sources/goose_opt/)"),
    ("clang / LLVM", "23.1.7", "Code-Erzeugung für Blood"),
    ("Python", "3.14.7 (uv-Build, Clang 22.1.3; experimentelles JIT)", "alle Python-Programme (<code>PYTHON_JIT=1</code>, <code>-OO</code>)"),
    ("Node.js", "v26.15.0", "alle JavaScript-Programme"),
]
BUILD = [
    ("C Original", "<code>gcc -pipe -Wall -O3 -fomit-frame-pointer -march=native</code>, je Programm Zusätze aus <code>build_c.sh</code>"),
    ("C optimiert", "wie C Original, zusätzlich <code>-flto</code> (<code>build_c_opt.sh</code>)"),
    ("Rust Original", "<code>opt-level=3</code>, <code>codegen-units=1</code>, <code>lto=false</code>, <code>-C target-cpu=native</code>"),
    ("Rust optimiert", "<code>opt-level=3</code>, <code>codegen-units=1</code>, <code>lto=&quot;fat&quot;</code>, <code>panic=&quot;abort&quot;</code>, <code>-C target-cpu=native</code>"),
    ("Blood", "<code>blood build --release --opt 3</code>, <code>BLOOD_CPU=native</code>"),
    ("Goose", "<code>goose build --cc gcc</code> (<code>build_goose.sh</code>); Quellen in <code>sources/goose/</code>, unoptimiert"),
    ("Goose optimiert", "<code>goose build --cc sources/goose_opt/goose_cc.sh</code> (Clang 23.1.7 <code>-O3 -march=native</code>; <code>build_goose_opt.sh</code>); Quellen in <code>sources/goose_opt/</code>"),
    ("C++", "Flags aus <code>sources/cpp/*.notes.txt</code> mit <code>-march=native</code> statt <code>-march=ivybridge</code> (<code>build_cpp.sh</code>)"),
    ("Go", "<code>go build</code>, <code>GOAMD64=v3</code>, <code>CGO_ENABLED=1</code> (<code>build_go.sh</code>)"),
    ("C++ optimiert", "wie C++, zusätzlich <code>-flto -std=c++20</code>; <code>mandelbrot</code> mit <code>-mno-fma -fno-finite-math-only -fopenmp</code> (<code>build_cpp_opt.sh</code>)"),
    ("Go optimiert", "wie Go, zusätzlich <code>GOEXPERIMENT=simd</code> (<code>build_go_opt.sh</code>)"),
    ("C#", "<code>dotnet publish -r linux-x64 -c Release</code> mit <code>PublishAot</code>, <code>OptimizationPreference=Speed</code>, <code>IlcInstructionSet=native</code>, <code>net11.0</code> (<code>build_csharp.sh</code>)"),
    ("C# optimiert", "wie C#, aber ohne Server- und Hintergrund-GC, mit <code>InvariantGlobalization</code> (<code>build_csharp_opt.sh</code>)"),
    ("Python (JIT)", "<code>PYTHON_JIT=1 python3.14 -OO</code> über <code>sources/support/python/run_fork.py</code> (setzt <code>multiprocessing</code> auf <code>fork</code> wie unter Python 3.13; Python 3.14 nutzt sonst <code>forkserver</code>); Wrapper aus <code>build_python.sh</code>"),
    ("JavaScript", "<code>node</code> mit den Quellen aus <code>sources/javascript/</code>; Wrapper aus <code>build_javascript.sh</code>; npm-Modul <code>mpzjs</code> 0.7.1"),
    ("Python optimiert", "<code>sources/python_opt/</code> mit demselben Aufruf wie Python (JIT); Wrapper aus <code>build_python_opt.sh</code>"),
    ("JavaScript optimiert", "<code>sources/javascript_opt/</code> mit Node.js; Wrapper aus <code>build_javascript_opt.sh</code>"),
]
LIBS = [
    ("glibc", "2.44", "alle Programme"), ("PCRE2", "10.50", "<code>regexredux</code>"),
    ("GMP", "6.3.0", "<code>pidigits</code> (C und Blood vom System, Rust über <code>rug</code> 1.31.0 / <code>gmp-mpfr-sys</code> 1.7.2)"),
    ("APR", "1.7.6", "<code>binarytrees</code> (nur C Original)"),
    ("rayon", "1.12.0", "parallele Rust-Programme"),
    ("oneTBB", "2023.3.0", "<code>binarytrees</code> (C++)"),
    ("Boost", "1.93.0", "<code>binarytrees</code>, <code>fasta</code>, <code>regexredux</code> (C++)"),
    ("go-pcre", "1.0.0", "<code>regexredux</code> (Go, Modul <code>github.com/GRbit/go-pcre</code>)"),
    ("Microsoft.Experimental.Collections", "corefxlab-Archivstand", "<code>DictionarySlim</code> für <code>knucleotide</code> (C#), Quellen in <code>sources/support/csharp/</code>"),
    ("mpzjs", "0.7.1", "<code>pidigits</code> (JavaScript, Node.js; bindet libgmp ein)"),
]


def build_series_page(series, all_series, outdir):
    num = series["num"]
    data = series["data"]
    vs = data["versions"]
    refs = set(data.get("ref_variants", []))
    vs_core = [v for v in vs if v not in refs] or list(vs)
    is_latest = num == all_series[-1]["num"]
    st = stats(data, vs_core)
    prefix = ""
    slug = f"serie-{num:02d}-{series['slug']}.html"

    prev_link = next_link = ""
    if num > 1:
        p = all_series[num - 2]
        prev_link = f'<a href="serie-{p["num"]:02d}-{p["slug"]}.html">← Messreihe {p["num"]:02d}: {p["title"]}</a>'
    if num < len(all_series):
        n = all_series[num]
        next_link = f'<a href="serie-{n["num"]:02d}-{n["slug"]}.html">Messreihe {n["num"]:02d}: {n["title"]} →</a>'
    head = site_header(f"Messreihe {num:02d} von {len(all_series):02d}", E(series["title"]), series["desc"])
    nav = f'<div class="series-nav"><a href="index.html">↑ Übersicht aller Messreihen</a><span>{prev_link}</span><span>{next_link}</span></div>'

    # Cards
    best_v = min(vs_core, key=lambda v: st[v]["geo"])
    best_time_v = min(vs_core, key=lambda v: st[v]["tsum"])
    best_mem_v = min(vs_core, key=lambda v: st[v]["rsum"])
    cards = f"""<div class="cards">
<div class="card"><div class="label">Varianten</div><div class="value">{len([v for v in vs_core if v != "blood_orig"])}</div><div class="note">je 5 Läufe, 10 Benchmarks{" + Blood (unoptimiert, Referenz)" if is_latest else (f" + {len(refs)} Referenzvarianten" if refs else "")}</div></div>
<div class="card"><div class="label">Schnellste Variante (geom. Mittel)</div><div class="value">{E(LABEL[best_v])}</div><div class="note">Faktor {st[best_v]["geo"]:.2f}× zur schnellsten je Benchmark</div></div>
<div class="card"><div class="label">Kleinste Summe Ø-Laufzeit</div><div class="value">{st[best_time_v]["tsum"]:.3f} s</div><div class="note">{E(LABEL[best_time_v])}</div></div>
<div class="card"><div class="label">Kleinste Summe Peak RSS</div><div class="value">{st[best_mem_v]["rsum"]:.1f} MiB</div><div class="note">{E(LABEL[best_mem_v])}</div></div>
</div>"""

    run_label = "5 Läufe je Programm (2 Tests: 15)" if is_latest else "5 Läufe je Programm"
    toolchain_chip = ("Toolchain: aktuelles Manifest" if is_latest
                      else "Toolchain: historisch (nicht je Serie archiviert)")
    chips = f"""<div class="chips"><span class="chip">Stand: {series["date"]}</span>
<span class="chip">Datei: <code>{E(series["file"])}</code></span>
<span class="chip">Rohdaten: <a href="assets/data/{E(series["file"])}">JSON</a></span>
<span class="chip">{run_label}</span><span class="chip">10 Benchmarks</span>
<span class="chip">{toolchain_chip}</span></div>"""

    badges = '<div class="badges" style="margin-top:.5rem">' + "".join(
        badge(v) + (' <span class="tag tag-ref">Referenz M14</span>' if v in refs else '') for v in vs) + "</div>"
    ref_note = ""
    if refs:
        ref_note = ('<p class="note"><strong>Referenz aus Messreihe 14:</strong> Goose und Goose optimiert wurden in '
                    'dieser Messreihe nicht neu gemessen; ihre Werte stammen aus Messreihe 14 und erscheinen in '
                    'Diagrammen sowie Benchmark-Tabellen zur Orientierung. Sie zählen nicht zur Rangfolge bzw. '
                    '„Schnellste Variante“ dieser Messreihe.</p>')
    toolbar = f"""<div class="toolbar" aria-label="Tabellenwerkzeuge">
<label>Benchmark-Filter
<select id="bench-filter">
<option value="all">Alle Benchmarks</option>
<option value="general">Nur allgemeine Benchmarks</option>
<option value="benchmark_specific">Nur benchmark-spezifisch</option>
</select></label>
<label><input type="checkbox" id="toggle-ci" checked> 95-%-CI anzeigen</label>
<label><input type="checkbox" id="toggle-fallback" checked> Fallbacks markieren</label>
<button type="button" id="csv-export" data-series="{num}">CSV exportieren</button>
</div>
<p class="muted small">Spalten lassen sich durch Klick auf den Tabellenkopf sortieren. Benchmark-spezifische Verfahren sind
als <span class="tag tag-benchmark_specific">benchmark-spezifisch</span> markiert; <span class="tag tag-general">allgemein</span>
steht für übergreifende Optimierungen. Fallback-Zellen sind schraffiert.</p>"""
    scatter_options = "".join(f'<option value="{E(n)}">{E(n)}</option>' for n in BENCH)

    # Summary table rows
    order = [v for v in SITE_ORDER if v in vs_core] if is_latest else sorted(vs_core, key=lambda v: st[v]["geo"])
    rows = []
    for v in order:
        rows.append(f"<tr><td>{badge(v)}</td><td>{st[v]['tsum']:.3f}</td><td>{st[v]['rsum']:.1f}</td>"
                    f"<td>{st[v]['wins']}</td><td>{st[v]['geo']:.2f}×</td></tr>")
    bo_note = ""
    if is_latest:
        bo_note = (f'<p class="muted small">Blood (unoptimiert): separater Neubau mit Blood 0.0.30 '
                   f'(<code>{E(BLOOD_ORIG["file"])}</code>), Referenz; nicht in dieser Messreihe neu gemessen. '
                   f'Die historische Ausgangsmessung (Blood 0.0.25) bleibt in Messreihe 01 erhalten.</p>')
    sum_table = f"""<div class="table-wrap"><table>
<thead><tr><th>Variante</th><th class="num">Summe Ø-Laufzeit [s]</th><th class="num">Summe Ø-Peak-RSS [MiB]</th>
<th class="num">Schnellste Werte</th><th class="num">Geom. Mittel Zeitfaktor</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>{bo_note}"""

    def th_v(v):
        base = th_variant(v)
        if v in refs:
            return base[:-5] + ' <span class="tag tag-ref">Referenz M14</span></th>'
        return base

    # Mean tables
    def means_table(getter, fmt, stats_key):
        head = "".join(th_v(v) for v in vs)
        body = []
        st_stats = series_stats(data).get(stats_key, {})
        for n in BENCH:
            vals = [getter(data, v, n) for v in vs]
            best = min(vals)
            cells = []
            for v, x in zip(vs, vals):
                sst = st_stats.get(v, {}).get(n)
                ci = ""
                if sst and sst.get("n", 1) > 1:
                    half = sst["ci95_high"] - sst["mean"]
                    ci = f'<br><span class="muted small ci">±{half:.4f}</span>' if stats_key == "timings" else f'<br><span class="muted small ci">±{half:.1f}</span>'
                tips = []
                if cell_fallback(v, n):
                    tips.append("Fallback/unveränderte Quelle")
                if sst:
                    if stats_key == "timings":
                        tips.append(f"Median: {sst['median']:.4f} s")
                        if "bootstrap_ci95_low" in sst:
                            tips.append(f"Bootstrap-95-%-CI: {sst['bootstrap_ci95_low']:.4f}–{sst['bootstrap_ci95_high']:.4f} s")
                    else:
                        tips.append(f"Median: {sst['median']:.1f} MiB")
                        if "bootstrap_ci95_low" in sst:
                            tips.append(f"Bootstrap-95-%-CI: {sst['bootstrap_ci95_low']:.1f}–{sst['bootstrap_ci95_high']:.1f} MiB")
                tip_attr = (' title="' + "; ".join(tips) + '"') if tips else ""
                cells.append(f'<td class="num{" best" if x == best else ""}{cell_class(v, n)}"{tip_attr}>{fmt(x)}{ci}</td>')
            body.append(f'<tr data-benchmark="{E(n)}" data-benchmark-category="{bench_category(n)}"><td>{bench_label(n)}</td>{''.join(cells)}</tr>')
        return f'<div class="table-wrap"><table class="sortable"><thead><tr><th>Benchmark</th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'

    # Individual runs table (min–max and mean per cell)
    def runs_table(raw, fmt):
        head = "".join(th_v(v) for v in vs)
        body = []
        for n in BENCH:
            cells = []
            for v in vs:
                xs = raw[v][n]
                cells.append(f'<td class="num{cell_class(v, n)}">{fmt(statistics.mean(xs))}<br><span class="muted small">'
                             f'{fmt(min(xs))}–{fmt(max(xs))}</span><br><span class="muted small">'
                             f'Median {fmt(statistics.median(xs))}</span></td>')
            body.append(f'<tr data-benchmark="{E(n)}" data-benchmark-category="{bench_category(n)}"><td>{bench_label(n)}</td>{''.join(cells)}</tr>')
        return f'<div class="table-wrap"><table class="sortable"><thead><tr><th>Benchmark</th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'

    ft = lambda x: f"{x:.4f}"
    fr = lambda x: f"{x:.1f}"
    cl = series_code_lines(data)
    if data.get("code_lines_source") == "backfilled_current_sources":
        cl_note = ("Für diese ältere Messreihe wurden die Codezeilen aus dem aktuellen Quellstand ergänzt; "
                   "ab Messreihe 14 werden sie bei jedem Messlauf im Ergebnis-JSON gespeichert.")
    else:
        cl_note = ("Die Codezeilen werden bei jedem Messlauf ermittelt und im Ergebnis-JSON gespeichert "
                   "(Schlüssel <code>code_lines</code>).")
    code_section = f"""<section id="codezeilen">
<h2>Codezeilen je Lösung (ohne Leerzeilen)</h2>
<p>Nicht-leere Zeilen der jeweiligen Programmquelle je Benchmark und Variante; Kommentare zählen mit,
Leerzeilen nicht. Gemeinsame Hilfsdateien, Build-Wrapper und externe Bibliotheken werden nicht mitgezählt.
{cl_note}</p>
<figure class="chart"><div class="chart-host" data-chart="code-lines" data-series="{num}"></div>
<figcaption>Codezeilen (ohne Leerzeilen) je Benchmark und Variante; dunklere Zellen bedeuten mehr Zeilen.
Die untere Zeile zeigt die Summe je Variante (inkl. Blood).</figcaption></figure>
{code_lines_table(vs, cl)}
</section>"""
    has_runtime = any(v in RUNTIME_VARIANTS for v in vs)
    sum_figs = f'<h3>Native/kompilierte Sprachen</h3><figure class="chart"><div class="chart-host" data-chart="sums" data-series="{num}" data-group="native"></div><figcaption>Summe der Mittelwerte über die zehn Benchmarks (nur native/kompilierte Sprachen). Links Laufzeit in Sekunden, rechts Peak RSS in MiB.</figcaption></figure>'
    time_figs = f'<h3>Native/kompilierte Sprachen</h3><figure class="chart"><div class="chart-host" data-chart="small-multiples" data-metric="time" data-series="{num}" data-group="native"></div><figcaption>Mittelwert aus 5 Läufen in Sekunden, logarithmische Achse (nur native/kompilierte Sprachen).</figcaption></figure>'
    rss_figs = f'<h3>Native/kompilierte Sprachen</h3><figure class="chart"><div class="chart-host" data-chart="small-multiples" data-metric="rss" data-series="{num}" data-group="native"></div><figcaption>Mittlerer Peak RSS aus 5 Läufen in MiB, logarithmische Achse (nur native/kompilierte Sprachen).</figcaption></figure>'
    box_figs = f'<h3>Native/kompilierte Sprachen</h3><figure class="chart"><div class="chart-host" data-chart="series-boxplot" data-series="{num}" data-group="native" data-title="Messreihe {num:02d}: {E(series["title"])} – Laufzeitfaktor zur schnellsten Variante"></div><figcaption>Jeder Punkt ist ein Benchmark; der Faktor bezieht sich auf die schnellste Variante der Gruppe. Der Kasten umfasst die mittlere Hälfte der Werte, der Strich darin ist der Median.</figcaption></figure>'
    scatter_figs = f'<h3>Native/kompilierte Sprachen</h3><figure class="chart"><div class="chart-host" data-chart="run-scatter" data-series="{num}" data-group="native" data-benchmark="binarytrees" data-metric="time"></div><figcaption>Jeder Punkt ist ein Einzellauf; der senkrechte Strich markiert den Mittelwert (logarithmische Achse).</figcaption></figure>'
    if has_runtime:
        sum_figs += f'<h3>Runtime/JIT-Sprachen (Python, JavaScript)</h3><figure class="chart"><div class="chart-host" data-chart="sums" data-series="{num}" data-group="runtime"></div><figcaption>Summe der Mittelwerte über die zehn Benchmarks (nur Runtime/JIT-Sprachen). Links Laufzeit in Sekunden, rechts Peak RSS in MiB.</figcaption></figure>'
        time_figs += f'<h3>Runtime/JIT-Sprachen (Python, JavaScript)</h3><figure class="chart"><div class="chart-host" data-chart="small-multiples" data-metric="time" data-series="{num}" data-group="runtime"></div><figcaption>Mittelwert aus 5 Läufen in Sekunden, logarithmische Achse (nur Runtime/JIT-Sprachen).</figcaption></figure>'
        rss_figs += f'<h3>Runtime/JIT-Sprachen (Python, JavaScript)</h3><figure class="chart"><div class="chart-host" data-chart="small-multiples" data-metric="rss" data-series="{num}" data-group="runtime"></div><figcaption>Mittlerer Peak RSS aus 5 Läufen in MiB, logarithmische Achse (nur Runtime/JIT-Sprachen).</figcaption></figure>'
        box_figs += f'<h3>Runtime/JIT-Sprachen (Python, JavaScript)</h3><figure class="chart"><div class="chart-host" data-chart="series-boxplot" data-series="{num}" data-group="runtime" data-title="Messreihe {num:02d}: {E(series["title"])} – Laufzeitfaktor zur schnellsten Variante"></div><figcaption>Jeder Punkt ist ein Benchmark; der Faktor bezieht sich auf die schnellste Variante der Gruppe. Der Kasten umfasst die mittlere Hälfte der Werte, der Strich darin ist der Median.</figcaption></figure>'
        scatter_figs += f'<h3>Runtime/JIT-Sprachen (Python, JavaScript)</h3><figure class="chart"><div class="chart-host" data-chart="run-scatter" data-series="{num}" data-group="runtime" data-benchmark="binarytrees" data-metric="time"></div><figcaption>Jeder Punkt ist ein Einzellauf; der senkrechte Strich markiert den Mittelwert (logarithmische Achse).</figcaption></figure>'
    body = f"""{head}
<main class="wrap">
{nav}
{cards}
{badges}
{chips}
{toolbar}
{ref_note}

<section>
<h2>Summen und Rang</h2>
{sum_figs}
{sum_table}
<p class="muted small">Geom. Mittel Zeitfaktor: geometrisches Mittel von Ø-Laufzeit / schnellste Variante, je Benchmark in dieser Messreihe (1,00× = überall vorn). „Schnellste Werte“ zählt die Benchmarks, in denen die Variante die schnellste ist. Diagramme sind nach nativen/kompilierten Sprachen und Runtime/JIT-Sprachen getrennt; die Tabellen zeigen alle Varianten.</p>
</section>

<section>
<h2>Laufzeit je Benchmark</h2>
{time_figs}
<h2>Speicher je Benchmark</h2>
{rss_figs}
</section>

<section>
<h2>Boxplot der Laufzeitfaktoren</h2>
{box_figs}
<p class="muted small">Boxplots getrennt nach nativen/kompilierten und Runtime/JIT-Sprachen; Bezug ist jeweils die schnellste Variante der Gruppe. Die Tabellen zeigen alle Varianten.</p>
</section>

<section>
<h2>Messwerte (Mittelwerte)</h2>
<h3>Laufzeit (Ø in Sekunden)</h3>
{means_table(T, ft, "timings")}
<h3>Peak RSS (Ø in MiB)</h3>
{means_table(R, fr, "rss_mib")}
</section>

<section>
<h2>Einzelmessungen</h2>
<details><summary>Laufzeit: Mittelwert und Spanne (Min–Max) der 5 Läufe je Benchmark und Variante</summary>
{runs_table(data["timings"], ft)}
</details>
<details><summary>Peak RSS: Mittelwert und Spanne (Min–Max) der 5 Läufe je Benchmark und Variante in MiB</summary>
{runs_table({v: {n: [kb / 1024.0 for kb in data["rss_kb"][v][n]] for n in BENCH} for v in vs}, fr)}
</details>
</section>

<section id="einzelwerte">
<h2>Streudiagramm der Einzelwerte</h2>
<div class="chart-controls"><label>Benchmark <select id="scatter-bench" data-series="{num}" data-metric="time">{scatter_options}</select></label></div>
{scatter_figs}
</section>
{code_section}
{nav}
</main>"""
    (OUT / slug).write_text(page(f"Messreihe {num:02d}: {series['title']}", body), encoding="utf-8")
    return slug




SCALING_SHOW = [("c_opt", "C opt"), ("cpp_opt", "C++ opt"), ("rust_opt", "Rust opt"),
                ("blood", "Blood opt"), ("goose", "Goose"), ("goose_opt", "Goose opt"),
                ("csharp_opt", "C# opt"), ("python_jit", "Python JIT"),
                ("python_opt", "Python opt"), ("javascript_opt", "JS opt")]


def _mean_vals(vals):
    return sum(vals) / len(vals) if vals else None


def scaling_html():
    if not SCALING:
        return ""
    rows = []
    for b in BENCH:
        bench = SCALING.get("benchmarks", {}).get(b)
        if not bench:
            continue
        pts = bench["points"]
        if not pts:
            continue
        last = pts[-1]
        cells = []
        for v, _ in SCALING_SHOW:
            val = _mean_vals(last.get("timings", {}).get(v, []))
            cells.append("–" if val is None else f"{val:.4f}")
        rows.append(
            f'<tr data-benchmark="{E(b)}" data-benchmark-category="{bench_category(b)}">'
            f'<td>{bench_label(b)}</td><td>{bench["sizes"][0]}–{bench["sizes"][-1]}</td>'
            + "".join(f'<td class="num">{x}</td>' for x in cells) + "</tr>")
    head = "".join(f'<th class="num">{E(lbl)} groß [s]</th>' for _, lbl in SCALING_SHOW)
    table = (f'<details><summary>Laufzeit bei der größten Eingabegröße je Benchmark (Mittel aus '
             f'{SCALING.get("runs", "?")} Läufen)</summary>'
             f'<div class="table-wrap"><table class="sortable"><thead><tr><th>Benchmark</th><th class="num">Größen</th>'
             f'{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div></details>')
    return f'''<section id="skalierung">
<h2>Skalierung über Eingabegrößen</h2>
<p>Zusätzlich zu den Standardgrößen wurden ausgewählte Benchmarks mit mehreren Eingabegrößen gemessen
({SCALING.get("runs", "?")} Läufe je Größe und Variante, Aufwärmlauf). Die interaktive Darstellung zeigt
Laufzeit bzw. Speicher logarithmisch über der Eingabegröße; Varianten lassen sich über die Legende ein- und ausblenden.</p>
<div class="chart-controls"><label>Metrik
<select id="scaling-metric"><option value="time">Laufzeit [s]</option><option value="rss">Peak RSS/PSS [MiB]</option></select>
</label></div>
<h3>Native/kompilierte Sprachen</h3>
<figure class="chart"><div class="chart-host" data-chart="scaling" data-metric="time" data-group="native"></div>
<figcaption>Skalierung über Eingabegrößen (log-log) für native/kompilierte Sprachen; Instruktionszahlen (perf) und CPU-Zeiten stehen in den Rohdaten.</figcaption></figure>
<h3>Runtime/JIT-Sprachen (Python, JavaScript)</h3>
<figure class="chart"><div class="chart-host" data-chart="scaling" data-metric="time" data-group="runtime" data-include-ref="goose"></div>
<figcaption>Skalierung über Eingabegrößen (log-log) für Runtime/JIT-Sprachen; Goose (unoptimiert, langsamste native Variante) ist als Referenz enthalten.</figcaption></figure>
{table}
<p class="muted small">Rohdaten: <a href="assets/data/scaling_results.json"><code>scaling_results.json</code></a>.
Die Standard-Messreihe oben nutzt unveränderte Standardgrößen; die Skalierung ist eine ergänzende Messung.</p>
</section>'''


def compiler_html():
    if not COMPILER:
        return ""
    rows = []
    for b in BENCH:
        g = COMPILER["means"]["timings"]["c"][b]
        cl = COMPILER["means"]["timings"]["c_clang"][b]
        go = COMPILER["means"]["timings"]["c_opt"][b]
        clo = COMPILER["means"]["timings"]["c_clang_opt"][b]
        rows.append(
            f'<tr data-benchmark="{E(b)}" data-benchmark-category="{bench_category(b)}">'
            f'<td>{bench_label(b)}</td><td class="num">{g:.4f}</td><td class="num">{cl:.4f}</td>'
            f'<td class="num">{cl / g:.2f}×</td><td class="num">{go:.4f}</td>'
            f'<td class="num">{clo:.4f}</td><td class="num">{clo / go:.2f}×</td></tr>')
    img = ('<figure class="chart"><div class="chart-host" data-chart="compiler-comparison"></div></figure>'
           if COMPILER else "")
    return f'''<section id="compiler">
<h2>Compilervergleich: GCC vs. Clang</h2>
<p>Ergänzende Messung derselben C-Quellen (Original in <code>sources/c/</code>, optimiert in <code>sources/c_opt/</code>)
mit GCC 16.2.1 und Clang 23.1.7 unter sonst gleichen Flags (<code>build_c_clang.sh</code>,
<code>build_c_clang_opt.sh</code>; unoptimiertes <code>mandelbrot</code> mit <code>-fgnu89-inline</code> für Clang).
Werte sind Ø-Laufzeiten aus 5 Läufen; <code>Clang/GCC &lt; 1</code> bedeutet Clang schneller.</p>
{img}
<div class="table-wrap"><table class="sortable"><thead><tr><th>Benchmark</th>
<th class="num">C Orig GCC [s]</th><th class="num">C Orig Clang [s]</th><th class="num">Clang/GCC</th>
<th class="num">C opt GCC [s]</th><th class="num">C opt Clang [s]</th><th class="num">Clang/GCC</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<p class="muted small">Rohdaten: <a href="assets/data/compiler_comparison.json"><code>compiler_comparison.json</code></a>.</p>
</section>'''


def matrix_html():
    if not MATRIX:
        return ""
    cols = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt", "blood_orig", "blood",
            "go", "go_opt", "csharp", "csharp_opt", "python_jit", "python_opt",
            "javascript", "javascript_opt"]
    letters = {"original": ("O", "cat-o"), "general": ("A", "cat-a"),
               "benchmark_specific": ("B", "cat-b"), "fallback": ("F", "cat-f")}
    head = "".join(f'<th title="{E(LABEL.get(v, v))}">{E(SHORT.get(v, v))}</th>' for v in cols)
    rows = []
    for b in BENCH:
        cells = "".join(
            f'<td class="{letters.get(MATRIX.get(b, {}).get(v, "original"), ("O", "cat-o"))[1]}" '
            f'title="{E(LABEL.get(v, v))}: {MATRIX.get(b, {}).get(v, "original")}">'
            f'{letters.get(MATRIX.get(b, {}).get(v, "original"), ("O", "cat-o"))[0]}</td>' for v in cols)
        rows.append(f'<tr><td>{bench_label(b)}</td>{cells}</tr>')
    return f'''<section id="matrix">
<h2>Optimierungsmatrix je Benchmark und Variante</h2>
<p>Klassifikation jeder Zelle: <span class="cat-o">O</span> = Original/unoptimiert,
<span class="cat-a">A</span> = allgemeine Optimierung, <span class="cat-b">B</span> = benchmark-spezifisch
(<code>fasta</code>, <code>knucleotide</code>), <span class="cat-f">F</span> = Fallback/unveränderte Quelle.
Die Einordnung ist auch in den Benchmark-Tabellen markiert.</p>
<div class="table-wrap"><table class="matrix-table"><thead><tr><th>Benchmark</th>{head}</tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<p class="muted small">Quelle: <a href="assets/data/optimization_matrix.json"><code>optimization_matrix.json</code></a>.</p>
</section>'''


def manifest_html():
    if not MANIFEST:
        return ""
    env = MANIFEST.get("environment", {})
    tool_rows = "".join(f'<tr><td>{E(k)}</td><td style="text-align:left"><code>{E(str(v))}</code></td></tr>'
                        for k, v in MANIFEST.get("tools", {}).items())
    lib_rows = "".join(f'<tr><td>{E(k)}</td><td><code>{E(str(v))}</code></td></tr>'
                       for k, v in MANIFEST.get("libraries", {}).items() if v)
    file_rows = "".join(f'<tr><td>{E(f["file"])}</td><td class="num">{f["bytes"]}</td>'
                        f'<td style="text-align:left"><code>{E(f["sha256"])}</code></td></tr>'
                        for f in MANIFEST.get("data_files", []))
    return f'''<section id="manifest">
<h2>Reproduzierbarkeit und Manifest</h2>
<p>Git-Commit: <code>{E(str(MANIFEST.get("git_commit")))}</code> · erzeugt: {E(str(MANIFEST.get("generated_at")))}
· CPU: {E(str(env.get("cpu_model")))} · Kernel: {E(str(env.get("kernel")))}
· Governor: {E(str(env.get("governor")))} · Boost: {E(str(env.get("boost")))}</p>
<p class="muted small">{E(str(MANIFEST.get("historical_series_note", "")))}</p>
<details><summary>Toolchain- und Bibliotheksversionen</summary>
<div class="table-wrap"><table><thead><tr><th>Werkzeug/Variante</th><th style="text-align:left">Version</th></tr></thead>
<tbody>{tool_rows}</tbody></table></div>
<div class="table-wrap"><table><thead><tr><th>Bibliothek</th><th>Version</th></tr></thead>
<tbody>{lib_rows}</tbody></table></div>
</details>
<details><summary>Rohdaten-Snapshots und SHA-256-Prüfsummen</summary>
<div class="table-wrap"><table><thead><tr><th>Datei</th><th class="num">Bytes</th><th style="text-align:left">SHA-256</th></tr></thead>
<tbody>{file_rows}</tbody></table></div>
</details>
<p class="muted small">Vollständiges Manifest: <a href="assets/data/measurement_manifest.json"><code>measurement_manifest.json</code></a>.
Ein-Kommando-Ablauf: <code>make bench</code> bzw. <code>python3 bench_pipeline.py --all</code>.</p>
</section>'''




def goose_compare_html():
    if not GOOSE_SIG and not GOOSE_COMPILER:
        return ""
    parts = ['<section id="goose-vergleich"><h2>Goose: Original vs. optimiert</h2>']
    parts.append('<p>Vergleich der unoptimierten Goose-Fassung mit der optimierten Fassung sowie Trennung von '
                 'Quellcode- und Compiler-Effekt (GCC vs. Clang). Optimierungen werden nur behalten, wenn sie '
                 'reproduzierbar schneller sind (mindestens 5 % Mittelwertverbesserung und keine Verschlechterung); '
                 'sonst bleibt die Originalquelle bzw. ein Fallback.</p>')
    if GOOSE_SIG:
        rows = []
        for r in GOOSE_SIG.get("rows", []):
            ci = f"{r['ci95_low']:.2f}×–{r['ci95_high']:.2f}×" if r.get("ci95_low") is not None else "–"
            sig = "ja" if r.get("significant") else "nein"
            rows.append(f'<tr><td>{E(r["benchmark"])}</td><td class="num">{r["old_mean_s"]:.4f}</td>'
                        f'<td class="num">{r["new_mean_s"]:.4f}</td><td class="num">{r["speedup"]:.2f}×</td>'
                        f'<td class="num">{ci}</td><td>{sig}</td></tr>')
        parts.append('<h3>Speedup mit Bootstrap-95-%-CI</h3><div class="table-wrap"><table class="sortable"><thead><tr>'
                     '<th>Benchmark</th><th class="num">Goose [s]</th><th class="num">Goose optimiert [s]</th>'
                     '<th class="num">Speedup</th><th class="num">95-%-CI</th><th>Signifikant</th></tr></thead>'
                     f'<tbody>{"".join(rows)}</tbody></table></div>')
    if GOOSE_COMPILER:
        rows = []
        for b in BENCH:
            g = GOOSE_COMPILER["means"]["timings"]["goose"][b]
            gg = GOOSE_COMPILER["means"]["timings"]["goose_opt_gcc"][b]
            gc = GOOSE_COMPILER["means"]["timings"]["goose_opt"][b]
            rows.append(f'<tr><td>{E(b)}</td><td class="num">{g:.4f}</td><td class="num">{gg:.4f}</td>'
                        f'<td class="num">{gc:.4f}</td><td class="num">{g/gg:.2f}×</td><td class="num">{gg/gc:.2f}×</td></tr>')
        img = '<figure class="chart"><div class="chart-host" data-chart="goose-compiler-comparison"></div></figure>'
        parts.append('<h3>Quellcode- vs. Compileroptimierung</h3>' + img +
                     '<div class="table-wrap"><table class="sortable"><thead><tr><th>Benchmark</th>'
                     '<th class="num">Goose (GCC) [s]</th><th class="num">Goose opt (GCC) [s]</th>'
                     '<th class="num">Goose opt (Clang) [s]</th><th class="num">Quelle GCC/Goose</th>'
                     '<th class="num">Compiler Clang/GCC</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>')
    parts.append('<p class="muted small">Rohdaten: <a href="assets/data/goose_significance.json"><code>goose_significance.json</code></a>, '
                 '<a href="assets/data/goose_compiler_comparison.json"><code>goose_compiler_comparison.json</code></a>.</p></section>')
    return "".join(parts)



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


def optimization_potential_rows(d, st):
    """Sprachen nach optimierter Leistung (geom. Mittel Zeitfaktor) sortiert."""
    rows = []
    for name, unopt, opt in LANG_PAIRS:
        if unopt not in d["versions"] or opt not in d["versions"]:
            continue
        su = sum(T(d, unopt, n) for n in BENCH)
        so = sum(T(d, opt, n) for n in BENCH)
        speedups = [T(d, unopt, n) / T(d, opt, n) for n in BENCH]
        geo_speedup = math.exp(sum(math.log(x) for x in speedups) / len(speedups))
        rows.append({
            "name": name, "unopt": unopt, "opt": opt,
            "sum_unopt": su, "sum_opt": so,
            "speedup_sum": su / so,
            "speedup_geo": geo_speedup,
            "saving_pct": (1.0 - so / su) * 100.0,
            "opt_geo": st[opt]["geo"],
            "wins": st[opt]["wins"],
        })
    rows.sort(key=lambda r: r["opt_geo"])
    return rows


COMPILE_TOOLS = {
    "C": "gcc 16.2.1",
    "C++": "g++ 16.2.1",
    "Rust": "rustc/cargo 1.101.0",
    "Go": "Go 1.27.5",
    "C#": ".NET 11.0.101 (Native AOT)",
    "Blood": "Blood 0.0.30",
    "Goose": "Goose 2026.6 (gcc / Clang 23)",
}


def compile_time_rows():
    """Compilezeiten je Sprache aus compile_times.json, sortiert nach Gesamtzeit aufsteigend."""
    variants = (COMPILE_TIMES or {}).get("variants", {})
    rows = []
    for name, unopt, opt in LANG_PAIRS:
        a = variants.get(unopt)
        b = variants.get(opt)
        if not a or not b:
            continue
        rows.append({
            "name": name, "tool": COMPILE_TOOLS.get(name, ""),
            "orig": a["median"], "opt": b["median"],
            "total": a["median"] + b["median"],
            "runs_orig": a.get("runs"), "runs_opt": b.get("runs"),
        })
    rows.sort(key=lambda r: r["total"])
    return rows


def output_token_rows(d, st, cl):
    """LLM-Output-Tokens je Sprache (Original/Optimiert) und relative Output-Token-Effizienz."""
    tokens = (OUTPUT_TOKENS or {}).get("variants", {})
    rows = []
    for name, unopt, opt in LANG_PAIRS:
        if unopt not in tokens or opt not in tokens:
            continue
        tu = tokens[unopt]["total"]
        to = tokens[opt]["total"]
        lines = cl[opt]["total"]
        raw = 1.0 / (st[opt]["geo"] * to)
        rows.append({
            "name": name, "unopt": unopt, "opt": opt,
            "tokens_orig": tu, "tokens_opt": to,
            "delta_pct": (to - tu) / tu * 100.0,
            "lines_opt": lines, "tokens_per_line": to / lines,
            "time_opt": st[opt]["tsum"], "opt_geo": st[opt]["geo"],
            "raw": raw,
        })
    rows.sort(key=lambda r: r["raw"], reverse=True)
    if rows:
        best = rows[0]["raw"]
        for r in rows:
            r["eff"] = r["raw"] / best * 100.0
    return rows


def parallel_tests(parall):
    p = parall or {}
    if "benchmarks" in p:
        tests = p.get("tests") or list(p["benchmarks"].keys())
        return [t for t in tests if t in p["benchmarks"] and p["benchmarks"][t].get("variants")]
    if "variants" in p:
        return [p.get("benchmark", "binarytrees")]
    return []


def parallel_rows(extra, parall, bench=None):
    p = parall or {}
    if "benchmarks" in p:
        tests = parallel_tests(p)
        if not tests:
            return []
        bench = bench if bench in p["benchmarks"] else tests[0]
        pv = p["benchmarks"][bench].get("variants", {})
    else:
        pv = p.get("variants", {})
    rows = []
    for v, r in pv.items():
        rows.append({"v": v, "wall": r["median_wall_s"], "cpu": r["median_cpu_s"],
                     "ratio": r["median_ratio"] or 0.0})
    rows.sort(key=lambda r: r["ratio"], reverse=True)
    return rows


def stability_rows(extra):
    rows = []
    for v, r in (extra or {}).get("stability", {}).items():
        rows.append({"v": v, **r})
    rows.sort(key=lambda r: r["median_spread"])
    return rows


def significance_rows(extra):
    rows = list((extra or {}).get("significance", []))
    rows.sort(key=lambda r: r["geo_speedup"], reverse=True)
    return rows


def parallel_scaling_tests(ps):
    p = ps or {}
    if "benchmarks" in p:
        tests = p.get("tests") or list(p["benchmarks"].keys())
        return [t for t in tests if t in p["benchmarks"] and p["benchmarks"][t].get("variants")]
    if "variants" in p:
        return [p.get("benchmark", "binarytrees")]
    return []


def parallel_scaling_rows(ps, bench=None):
    p = ps or {}
    if "benchmarks" in p:
        tests = parallel_scaling_tests(p)
        if not tests:
            return []
        bench = bench if bench in p["benchmarks"] else tests[0]
        data = p["benchmarks"][bench].get("variants", {})
    else:
        data = p.get("variants", {})
    rows = []
    for v, levels in data.items():
        rows.append({
            "v": v,
            "times": {n: levels[str(n)]["wall_median_s"] for n in (1, 2, 4, 6, 12)},
            "s6": levels["6"]["speedup"], "e6": levels["6"]["efficiency_pct"],
            "s12": levels["12"]["speedup"], "e12": levels["12"]["efficiency_pct"],
        })
    rows.sort(key=lambda r: r["s6"], reverse=True)
    return rows


def energy_tests(e):
    p = e or {}
    if "benchmarks" in p:
        tests = p.get("tests") or list(p["benchmarks"].keys())
        return [t for t in tests if t in p["benchmarks"] and p["benchmarks"][t].get("variants")]
    if p.get("available") and p.get("variants"):
        return [p.get("benchmark", "binarytrees")]
    return []


def energy_rows(e, bench=None):
    p = e or {}
    if "benchmarks" in p:
        tests = energy_tests(p)
        bench = bench if bench in p["benchmarks"] else tests[0]
        pv = p["benchmarks"][bench].get("variants", {})
    else:
        pv = p.get("variants", {})
    rows = [(r.get("perf_per_watt_rel") or 0.0, v, r) for v, r in pv.items()]
    rows.sort(key=lambda x: -x[0])
    return rows

def build_index(series):
    last = series[-1]
    last_num = last["num"]
    d = last["data"]
    st = stats(d)
    vs = d["versions"]
    # final cards
    best_opt = min(vs, key=lambda v: st[v]["geo"])
    c_before = next(s for s in series if s["file"] == "bench_results_csharp.json")
    sb = stats(c_before["data"])
    cards = f"""<div class="cards">
<div class="card"><div class="label">Schnellste Variante im Gesamtstand</div><div class="value">{E(LABEL[best_opt])}</div><div class="note">geom. Mittel {st[best_opt]["geo"]:.2f}× zur schnellsten je Benchmark</div></div>
<div class="card"><div class="label">Python 3.14 optimiert</div><div class="value">{st["python_opt"]["tsum"]:.2f} s</div><div class="note">{st["python_opt"]["geo"]:.2f}× · vorher {st["python_jit"]["tsum"]:.2f} s</div></div>
<div class="card"><div class="label">JavaScript optimiert</div><div class="value">{st["javascript_opt"]["tsum"]:.2f} s</div><div class="note">{st["javascript_opt"]["geo"]:.2f}× · vorher {st["javascript"]["tsum"]:.2f} s</div></div>
<div class="card"><div class="label">C# optimiert</div><div class="value">{st["csharp_opt"]["geo"]:.2f}×</div><div class="note">vorher {sb["csharp"]["geo"]:.2f}× (unoptimiert)</div></div>
</div>"""

    # final table (all variants sums and rank, sorted by geo)
    order = sorted(vs, key=lambda v: st[v]["geo"])
    cl_last = series_code_lines(d)
    frows = "".join(
        f"<tr><td>{badge(v)}</td><td>{st[v]['tsum']:.3f}</td><td>{st[v]['rsum']:.1f}</td>"
        f"<td>{st[v]['wins']}</td><td>{st[v]['geo']:.2f}×</td>"
        f"<td>{cl_last[v]['total']}</td></tr>" for v in order)
    final_table = f"""<div class="table-wrap"><table>
<thead><tr><th>Variante</th><th class="num">Summe Ø-Laufzeit [s]</th><th class="num">Summe Ø-Peak-RSS [MiB]</th>
<th class="num">Schnellste Werte</th><th class="num">Geom. Mittel Zeitfaktor</th>
<th class="num">Codezeilen (Summe)</th></tr></thead>
<tbody>{frows}</tbody></table></div>
<p class="muted small">Blood (unoptimiert): separater Neubau mit Blood 0.0.30 (<code>{E(BLOOD_ORIG["file"])}</code>), Referenz; nicht in Messreihe {last_num} neu gemessen. Die historische Ausgangsmessung (Blood 0.0.25) bleibt in Messreihe 01 erhalten. Blood optimiert: Neumessung mit Blood 0.0.30 in Messreihe {last_num}.</p>"""

    # Optimierungspotenzial der Sprachen: (unoptimiert -> optimiert), sortiert nach optimierter Leistung
    pot_rows = optimization_potential_rows(d, st)
    pot_html_rows = ""
    for place, r in enumerate(pot_rows, 1):
        pot_html_rows += (
            f"<tr><td><strong>{place}</strong></td><td><strong>{E(r['name'])}</strong></td>"
            f"<td>{r['sum_unopt']:.3f}</td><td>{r['sum_opt']:.3f}</td>"
            f"<td>{r['speedup_sum']:.2f}×</td><td>{r['speedup_geo']:.2f}×</td>"
            f"<td>{r['saving_pct']:.1f} %</td><td>{r['wins']}</td>"
            f"<td>{r['opt_geo']:.2f}×</td></tr>")
    opt_potential_table = f"""<h3 id="optimierungspotenzial">Optimierungspotenzial der Sprachen</h3>
<p>Vergleich der unoptimierten mit der optimierten Fassung je Sprache, sortiert nach dem
geom. Mittel Zeitfaktor der optimierten Fassung (kleiner = schneller, wie in der Rangliste oben).
<span class="muted small">Speedup Summe = Summe Ø-Zeit unoptimiert / Summe Ø-Zeit optimiert;
Optimierungspotenzial (geom. Mittel) = geom. Mittel der Speedups je Benchmark;
Zeitersparnis = (1 − Summe optimiert / Summe unoptimiert) × 100.</span></p>
<div class="table-wrap"><table>
<thead><tr><th>Rang</th><th>Sprache</th><th class="num">Summe unoptimiert [s]</th>
<th class="num">Summe optimiert [s]</th><th class="num">Speedup Summe</th>
<th class="num">Optimierungspotenzial (geom. Mittel)</th><th class="num">Zeitersparnis</th>
<th class="num">Bestwerte</th><th class="num">Opt. Zeitfaktor (geom. Mittel)</th></tr></thead>
<tbody>{pot_html_rows}</tbody></table></div>"""

    ct_rows = compile_time_rows()
    ct_html_rows = ""
    for place, r in enumerate(ct_rows, 1):
        ct_html_rows += (
            f"<tr><td><strong>{place}</strong></td><td><strong>{E(r['name'])}</strong></td>"
            f"<td style='text-align:left'>{E(r['tool'])}</td>"
            f"<td>{r['orig']:.2f}</td><td>{r['opt']:.2f}</td><td><strong>{r['total']:.2f}</strong></td></tr>")
    ct_measured = (COMPILE_TIMES or {}).get("measured_at", "")
    ct_method = (COMPILE_TIMES or {}).get("method", "")
    compile_table = f"""<h3 id="compilezeiten">Compilezeiten der kompilierten Sprachen</h3>
<p>Wall-Clock-Zeit zum Bauen aller <strong>10 Benchmark-Programme je Variante</strong> mit den vorhandenen
Build-Skripten/Befehlen, sortiert nach der Gesamtzeit beider Varianten (kürzeste zuerst).
<span class="muted small">Sauberer Build ohne vorgewärmten Build-Cache: C/C++/Goose mit frischem Ausgabeverzeichnis,
Go mit frischem <code>GOCACHE</code>, Rust mit frischem <code>CARGO_TARGET_DIR</code>, C# mit frischen
Projekt-/Ausgabeverzeichnissen und beendeten Build-Servern, Blood mit <code>BLOOD_OBJ_CACHE=0</code>.
Angegeben ist der Median aus 2–3 Läufen. Keine Python-/JavaScript-Wrapper (nicht kompiliert).</span></p>
<div class="table-wrap"><table>
<thead><tr><th>Rang</th><th>Sprache</th><th>Toolchain</th><th class="num">Original [s]</th>
<th class="num">Optimiert [s]</th><th class="num">Gesamt [s]</th></tr></thead>
<tbody>{ct_html_rows}</tbody></table></div>
<p class="muted small">Messung: <code>measure_compile_times.py</code> → <code>compile_times.json</code>{(' · ' + E(ct_measured)) if ct_measured else ''}. {E(ct_method)}</p>"""

    ot_rows = output_token_rows(d, st, cl_last)
    ot_html_rows = ""
    for place, r in enumerate(ot_rows, 1):
        ot_html_rows += (
            f"<tr><td><strong>{place}</strong></td><td><strong>{E(r['name'])}</strong></td>"
            f"<td>{r['tokens_orig']}</td><td>{r['tokens_opt']}</td>"
            f"<td>{r['delta_pct']:+.1f} %</td><td>{r['lines_opt']}</td>"
            f"<td>{r['tokens_per_line']:.2f}</td><td>{r['time_opt']:.3f}</td>"
            f"<td>{r['opt_geo']:.2f}×</td><td><strong>{r['eff']:.1f}</strong></td></tr>")
    tokenizer = E((OUTPUT_TOKENS or {}).get("tokenizer", "tiktoken o200k_base"))
    output_token_table = f"""<h3 id="outputtokens">Output-Token-Effizienz (LLM-Ausgabe-Tokens)</h3>
<p>Tokenisierung der Quelltexte mit <code>{tokenizer}</code> als standardisierter Proxy für die
Ausgabe-Tokens, die ein LLM zum Erzeugen der zehn Programme ausgeben müsste, kombiniert mit der
gemessenen Performance. Sortiert nach Output-Token-Effizienz (höher = besser).
<span class="muted small">Tokens = Summe über die zehn Programmquellen je Variante (inkl. Kommentare/Leerzeilen;
gemeinsame Hilfsdateien und Build-Wrapper nicht gezählt). Δ Tokens = Optimiert gegenüber Original.
Output-Token-Effizienz = 1 / (opt. Zeitfaktor × Output-Tokens optimiert), normiert auf den besten Wert = 100.
Andere LLM-Tokenizer können leicht abweichende Tokenzahlen liefern.</span></p>
<div class="table-wrap"><table>
<thead><tr><th>Rang</th><th>Sprache</th><th class="num">Tokens Original</th>
<th class="num">Tokens Optimiert</th><th class="num">Δ Tokens</th><th class="num">Zeilen optimiert</th>
<th class="num">Tokens/Zeile</th><th class="num">Summe Ø-Laufzeit opt. [s]</th>
<th class="num">Opt. Zeitfaktor</th><th class="num">Output-Token-Effizienz</th></tr></thead>
<tbody>{ot_html_rows}</tbody></table></div>
<p class="muted small">Messung: <code>measure_output_tokens.py</code> → <code>output_tokens.json</code> ({tokenizer}).</p>"""

    pareto_block = f"""<h3 id="pareto">Pareto: Laufzeit × Output-Tokens × Compilezeit</h3>
<figure class="chart"><div class="chart-host" data-chart="pareto"></div>
<figcaption>Optimierte Fassungen: X = Output-Tokens (<code>tiktoken o200k_base</code>), Y = Summe Ø-Laufzeit (logarithmisch),
Blasengröße = Compilezeit optimiert; gestrichelt die Pareto-Front (Goose → Go → C# → Rust).
Python und JavaScript sind nicht kompiliert und haben eine kleine Blase. Interaktive JavaScript-/SVG-Darstellung
im Browser aus <code>bench_results_python_js_opt.json</code>, <code>output_tokens.json</code> und <code>compile_times.json</code>
(für den Bericht erzeugt <code>plot_pareto.py</code> zusätzlich <code>pareto.svg</code>).</figcaption></figure>"""

    ptests = parallel_tests(PARALLELISM)
    if ptests:
        p_options = "".join(f'<option value="{E(t)}">{E(t)}</option>' for t in ptests)
        panels = []
        for idx, test in enumerate(ptests):
            pr_rows = parallel_rows(EXTRA_METRICS, PARALLELISM, test)
            pr_html = "".join(
                f"<tr><td><strong>{i}</strong></td><td>{badge(r['v'])}</td>"
                f"<td>{r['wall']:.3f}</td><td>{r['cpu']:.3f}</td><td><strong>{r['ratio']:.2f}×</strong></td></tr>"
                for i, r in enumerate(pr_rows, 1))
            binfo = PARALLELISM["benchmarks"][test]
            args_txt = " ".join(map(str, binfo.get("args") or [])) or "–"
            stdin_txt = binfo.get("stdin") or "–"
            hidden = "" if idx == 0 else " hidden"
            panels.append(f"""<div class="parallel-test-panel" data-test="{E(test)}"{hidden}>
<p class="muted small">Test: <code>{E(test)}</code> · Argument(e): <code>{E(args_txt)}</code> · stdin: <code>{E(stdin_txt)}</code>
· {len(pr_rows)} Varianten · Median aus 2 Läufen je Variante.</p>
<div class="table-wrap"><table>
<thead><tr><th>Rang</th><th>Variante</th><th class="num">Wall-Zeit [s]</th>
<th class="num">CPU-Zeit [s]</th><th class="num">CPU / Wall</th></tr></thead>
<tbody>{pr_html}</tbody></table></div></div>""")
        parallel_table = f"""<h3 id="parallelitaet">Parallelitätseffizienz (CPU-Zeit / Wall-Zeit)</h3>
<p>Dedizierte Messung mit auswählbarem Benchmark-Test (Combobox unten): CPU-Zeit = User + System;
ein Verhältnis über 1 zeigt parallele CPU-Nutzung, ca. 1 bedeutet Single-Thread. Pro Test und Variante
2 Läufe mit <code>bench_runner</code>, Median; sortiert nach CPU/Wall absteigend.
<span class="muted small">Gemessen mit <code>measure_parallelism.py</code> → <code>parallelism.json</code>
(Tests: {E(", ".join(ptests))}).</span></p>
<div class="parallel-picker" style="display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;margin:.5rem 0 .9rem">
<label for="parallel-test-select"><strong>Benchmark-Test wählen:</strong></label>
<select id="parallel-test-select" style="font:inherit;padding:.35rem .6rem;border:1px solid #cbd5e1;border-radius:7px;background:#fff;color:#1b2733">{p_options}</select>
</div>
{"".join(panels)}
<script>
(function() {{
  var sel = document.getElementById("parallel-test-select");
  if (!sel) return;
  var panels = document.querySelectorAll(".parallel-test-panel");
  function update() {{
    for (var i = 0; i < panels.length; i++) {{
      panels[i].hidden = panels[i].getAttribute("data-test") !== sel.value;
    }}
  }}
  sel.addEventListener("change", update);
  update();
}})();
</script>"""
    else:
        parallel_table = ""

    st_rows = stability_rows(EXTRA_METRICS)
    st_html = "".join(
        f"<tr><td><strong>{i}</strong></td><td>{badge(r['v'])}</td>"
        f"<td>{r['median_spread']:.3f}×</td><td>{r['max_spread']:.3f}×</td>"
        f"<td>{r['median_ci95_pct']:.2f} %</td><td>{r['median_bootstrap_ci95_pct']:.2f} %</td>"
        f"<td>{r['runs_total']}</td><td>{r['benchmarks_over_1_25']}</td></tr>"
        for i, r in enumerate(st_rows, 1))
    sg_rows = significance_rows(EXTRA_METRICS)
    sg_html = ""
    for r in sg_rows:
        slower = [x["benchmark"] for x in r["rows"] if x["verdict"] == "langsamer"]
        ns = [x["benchmark"] for x in r["rows"] if x["verdict"] == "nicht signifikant"]
        detail = []
        if slower:
            detail.append("signifikant langsamer: " + ", ".join(slower))
        if ns:
            detail.append("nicht signifikant: " + ", ".join(ns))
        detail_txt = "; ".join(detail) if detail else "alle 10 Benchmarks signifikant schneller"
        sg_html += (
            f"<tr><td><strong>{E(r['language'])}</strong></td><td>{r['geo_speedup']:.2f}×</td>"
            f"<td class='num'>{r['faster']}</td><td class='num'>{r['not_significant']}</td>"
            f"<td class='num'>{r['slower']}</td><td style='text-align:left' class='muted small'>{E(detail_txt)}</td></tr>")
    stability_block = f"""<h3 id="stabilitaet">Stabilität und Signifikanz</h3>
<h4>Stabilität der Zeitmessungen</h4>
<p>Streuung der Einzelwerte je Variante über die zehn Benchmarks, sortiert nach medianer Streuung
(max/min; 1,000× = keine Streuung; kleinere Werte = stabiler). Die KI-Spalten zeigen die mediane
Halbbreite des 95-%-Konfidenzintervalls bzw. des Bootstrap-95-%-KI in Prozent des Mittelwerts.
<span class="muted small">Berechnet mit <code>compute_extra_metrics.py</code> → <code>extra_metrics.json</code>.</span></p>
<div class="table-wrap"><table>
<thead><tr><th>Rang</th><th>Variante</th><th class="num">Median Streuung (max/min)</th>
<th class="num">Max Streuung</th><th class="num">Median 95-%-KI (±)</th>
<th class="num">Median Bootstrap-KI (±)</th><th class="num">Läufe gesamt</th>
<th class="num">Benchmarks &gt; 1,25×</th></tr></thead>
<tbody>{st_html}</tbody></table></div>
<h4>Signifikanz der Optimierung (Bootstrap-95-%-CI)</h4>
<p>Vergleich der optimierten gegen die unoptimierte Fassung je Sprache. Für jeden Benchmark wurde der
Speedup mit 2000 Bootstrap-Resamples aus den Einzelwerten geschätzt; ein Benchmark gilt als signifikant,
wenn das 95-%-CI den Wert 1,00 nicht enthält. Sortiert nach geometrischem Mittel des Speedups.</p>
<div class="table-wrap"><table>
<thead><tr><th>Sprache</th><th class="num">Speedup (geom. Mittel)</th>
<th class="num">Signifikant schneller</th><th class="num">Nicht signifikant</th>
<th class="num">Signifikant langsamer</th><th>Details</th></tr></thead>
<tbody>{sg_html}</tbody></table></div>"""

    ps = PARALLEL_SCALING or {}
    stests = parallel_scaling_tests(ps)
    if stests:
        s_options = "".join(f'<option value="{E(t)}">{E(t)}</option>' for t in stests)
        s_panels = []
        for idx, test in enumerate(stests):
            s_rows = parallel_scaling_rows(ps, test)
            s_html = "".join(
                f"<tr><td>{i}</td><td>{badge(r['v'])}</td>" +
                "".join(f"<td>{r['times'][n]:.3f}</td>" for n in (1, 2, 4, 6, 12)) +
                f"<td><strong>{r['s6']:.2f}×</strong></td><td>{r['e6']:.0f} %</td>"
                f"<td><strong>{r['s12']:.2f}×</strong></td><td>{r['e12']:.0f} %</td></tr>"
                for i, r in enumerate(s_rows, 1))
            info = ps["benchmarks"][test]
            args_txt = " ".join(map(str, info.get("args") or [])) or "–"
            stdin_txt = info.get("stdin") or "–"
            hidden = "" if idx == 0 else " hidden"
            s_panels.append(f"""<div class="scaling-test-panel" data-test="{E(test)}"{hidden}>
<p class="muted small">Test: <code>{E(test)}</code> · Argument(e): <code>{E(args_txt)}</code> · stdin: <code>{E(stdin_txt)}</code> · 7 optimierte Varianten, Median aus 2 Läufen je Stufe.</p>
<figure class="chart"><div class="chart-host" data-chart="parallel-scaling" data-test="{E(test)}"></div>
<figcaption>Interaktive JavaScript-/SVG-Darstellung: Speedup und parallele Effizienz der optimierten Fassungen am Benchmark
<code>{E(test)}</code> (Legende anklickbar). 6 CPUs entsprechen den physischen Kernen; 12 logische CPUs bringen durch
SMT/Overhead meist keinen zusätzlichen Gewinn. Statische SVG für den Bericht: <code>plot_parallel_scaling.py</code>.</figcaption></figure>
<div class="table-wrap"><table>
<thead><tr><th>Rang</th><th>Variante</th><th class="num">1 CPU [s]</th><th class="num">2 CPUs [s]</th>
<th class="num">4 CPUs [s]</th><th class="num">6 CPUs [s]</th><th class="num">12 CPUs [s]</th>
<th class="num">Speedup 6</th><th class="num">Effizienz 6</th><th class="num">Speedup 12</th><th class="num">Effizienz 12</th></tr></thead>
<tbody>{s_html}</tbody></table></div></div>""")
        scaling_block = f"""<h3 id="skalierung_threads">Multicore-Skalierung</h3>
<p>Optimierte Fassungen der nativen/kompilierten Sprachen bei 1, 2, 4, 6 und 12 logischen CPUs.
CPU-Bindung über <code>taskset</code>, zusätzlich Thread-Limits der Laufzeiten (<code>OMP_NUM_THREADS</code>,
<code>RAYON_NUM_THREADS</code>, <code>BLOOD_THREADS</code>, <code>GOMAXPROCS</code>, <code>DOTNET_PROCESSOR_COUNT</code>).
CPUs 0–5 sind die 6 physischen Kerne, CPUs 0–11 schließen die SMT-Geschwister ein. Speedup = T(1)/T(n),
Effizienz = Speedup/n. Median aus 2 Läufen je Stufe. Test über die Combobox wählbar.
<span class="muted small">Messung: <code>measure_parallel_scaling.py</code> → <code>parallel_scaling.json</code>;
Grafik im Browser aus <code>parallel_scaling.json</code>; statische SVG für den Bericht: <code>plot_parallel_scaling.py</code>.</span></p>
<div class="parallel-picker" style="display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;margin:.5rem 0 .9rem">
<label for="scaling-test-select"><strong>Benchmark-Test wählen:</strong></label>
<select id="scaling-test-select" style="font:inherit;padding:.35rem .6rem;border:1px solid #cbd5e1;border-radius:7px;background:#fff;color:#1b2733">{s_options}</select>
</div>
{"".join(s_panels)}
<script>
(function() {{
  var sel = document.getElementById("scaling-test-select");
  if (!sel) return;
  var panels = document.querySelectorAll(".scaling-test-panel");
  function update() {{
    for (var i = 0; i < panels.length; i++) {{
      panels[i].hidden = panels[i].getAttribute("data-test") !== sel.value;
    }}
  }}
  sel.addEventListener("change", update);
  update();
}})();
</script>"""
    else:
        scaling_block = ""

    energy = ENERGY or {}
    etests = energy_tests(energy)
    if etests:
        e_options = "".join(f'<option value="{E(t)}">{E(t)}</option>' for t in etests)
        e_panels = []
        for idx, test in enumerate(etests):
            en_rows = energy_rows(energy, test)
            en_html = "".join(
                f"<tr><td>{i}</td><td>{badge(v)}</td><td>{r['wall_median_s']:.3f}</td>"
                f"<td>{r['energy_median_j']:.2f}</td><td>{r['power_median_w']:.1f}</td>"
                f"<td><strong>{r['perf_per_watt_rel']:.1f}</strong></td></tr>"
                for i, (_, v, r) in enumerate(en_rows, 1))
            binfo = energy["benchmarks"][test] if "benchmarks" in energy else energy
            args_txt = " ".join(map(str, binfo.get("args") or [])) or "–"
            stdin_txt = binfo.get("stdin") or "–"
            hidden = "" if idx == 0 else " hidden"
            e_panels.append(f"""<div class="energy-test-panel" data-test="{E(test)}"{hidden}>
<p class="muted small">Test: <code>{E(test)}</code> · Argument(e): <code>{E(args_txt)}</code> · stdin: <code>{E(stdin_txt)}</code> · RAPL-Paketenergie, Median aus 2 Läufen.</p>
<div class="table-wrap"><table>
<thead><tr><th>Rang</th><th>Variante</th><th class="num">Wall-Zeit [s]</th>
<th class="num">Energie [J]</th><th class="num">Leistung [W]</th>
<th class="num">Performance pro Watt (relativ)</th></tr></thead>
<tbody>{en_html}</tbody></table></div></div>""")
        energy_block = f"""<h3 id="energie">Energieverbrauch / Performance pro Watt</h3>
<p>RAPL-Paketenergie (Domain <code>package-0</code>), Median aus 2 Läufen. Leistung = Energie / Wall-Zeit;
Performance pro Watt = 1 / (Wall-Zeit × Energie), normiert auf den besten Wert = 100 (höher = besser).
Test über die Combobox wählbar.
<span class="muted small">Messung: <code>measure_energy.py</code> → <code>energy_results.json</code>.
Weitere Tests nach Root-Lauf: <code>sudo python3 measure_energy.py --tests binarytrees,fannkuchredux,...</code>.</span></p>
<div class="parallel-picker" style="display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;margin:.5rem 0 .9rem">
<label for="energie-test-select"><strong>Benchmark-Test wählen:</strong></label>
<select id="energie-test-select" style="font:inherit;padding:.35rem .6rem;border:1px solid #cbd5e1;border-radius:7px;background:#fff;color:#1b2733">{e_options}</select>
</div>
{"".join(e_panels)}
<script>
(function() {{
  var sel = document.getElementById("energie-test-select");
  if (!sel) return;
  var panels = document.querySelectorAll(".energy-test-panel");
  function update() {{
    for (var i = 0; i < panels.length; i++) {{
      panels[i].hidden = panels[i].getAttribute("data-test") !== sel.value;
    }}
  }}
  sel.addEventListener("change", update);
  update();
}})();
</script>"""
    else:
        reason = E(str(energy.get("reason", "RAPL-Schnittstelle nicht verfügbar")))
        hint = E(str(energy.get("hint", "")))
        energy_block = f"""<h3 id="energie">Energieverbrauch / Performance pro Watt</h3>
<div class="note"><strong>Derzeit nicht messbar:</strong> {reason}.<br>
Die RAPL-Energiedateien (<code>energy_uj</code>) sind auf diesem System nur für <code>root</code> lesbar.
Das Messskript ist vorbereitet; für eine echte Messung:<br>
<code>sudo python3 measure_energy.py && python3 bench_pipeline.py --site</code>
<span class="muted small">({hint})</span></div>"""

    extended_html = '<section id="erweitert">' + extended_site.render_extended_html(d, st, cl_last) + '</section>'
    # series cards
    scards = []
    for s in series:
        data = s["data"]
        svs = data["versions"]
        ss = stats(data)
        bv = min(svs, key=lambda v: ss[v]["geo"])
        scards.append(f"""<article class="series-card">
<h3><span class="num">{s["num"]:02d}</span><a href="serie-{s["num"]:02d}-{s["slug"]}.html">{s["title"]}</a></h3>
<p>{s["desc"]}</p>
<div class="badges">{"".join(badge(v) for v in svs)}</div>
<div class="meta">Stand {s["date"]} · Schnellste (geom. Mittel): <strong>{E(LABEL[bv])}</strong> ({ss[bv]["geo"]:.2f}×) · Summe Ø-Zeit {ss[bv]["tsum"]:.3f} s · <a href="serie-{s["num"]:02d}-{s["slug"]}.html">Zur Messreihe →</a></div>
</article>""")

    comp_rows = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td style='text-align:left'>{E(c)}</td></tr>" for a, b, c in COMPILERS)
    build_rows = "".join(f"<tr><td>{E(a)}</td><td style='text-align:left'>{b}</td></tr>" for a, b in BUILD)
    lib_rows = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td style='text-align:left'>{c}</td></tr>" for a, b, c in LIBS)
    data_links = []
    for s in series:
        data_links.append(f'<li><a href="assets/data/{E(s["file"])}"><code>{E(s["file"])}</code></a> – Messreihe {s["num"]:02d}: {s["title"]}</li>')
    data_links.append('<li><a href="assets/data/bench_results.json"><code>bench_results.json</code></a> – byteweise identisch mit <code>bench_results_opt2.json</code> (Blood Runde 2)</li>')

    head = site_header("Benchmark-Vergleich · Alle Messreihen",
                       "C, C++, Rust, Go, Blood, C#, Python und JavaScript im Benchmark-Vergleich",
                       "Zehn Benchmarks aus dem Computer Language Benchmarks Game auf einem AMD Ryzen 5 5500 – "
                       "alle Messreihen von der Ausgangsmessung bis zum optimierten Gesamtstand, mit Diagrammen und Rohdaten.")
    body = f"""{head}
<main class="wrap">
<p class="lead">Diese Seite fasst <strong>alle {len(series)} Messreihen</strong> des Projekts zusammen. Jede Messreihe wurde
mit denselben zehn Benchmarks, fünf Läufen je Programm und rotierender Reihenfolge gemessen. Die Detailseiten zeigen
Laufzeit und Peak RSS je Benchmark, Summen, Boxplots und die Einzelmessungen. Stand: {series[-1]["date"]}.</p>

<section id="gesamtstand">
<h2>Aktueller Gesamtstand</h2>
<p>Messreihe {last_num} (<a href="serie-{last_num:02d}-{last["slug"]}.html">{last["title"]}</a>) enthält alle
17 Varianten sowie Blood (unoptimiert) als Referenz; Goose 2026.6 ist mit einer unoptimierten und einer optimierten Fassung vertreten. Blood optimiert steht für die optimierte Fassung aus Runde 3.</p>
{cards}
{final_table}
{opt_potential_table}
{compile_table}
{output_token_table}
{pareto_block}
{parallel_table}
{scaling_block}
{energy_block}
{stability_block}
{extended_html}
<h3>Unoptimierte Fassungen – Native/kompilierte Sprachen</h3>
<figure class="chart"><div class="chart-host" data-chart="boxplot" data-set="unoptimized" data-group="native"></div>
<figcaption>Nur unoptimierte native/kompilierte Fassungen (C, C++, Rust, Blood, Goose, Go, C#). Bezug: 1× = schnellste unoptimierte Variante der Gruppe je Benchmark.</figcaption></figure>
<h3>Unoptimierte Fassungen – Runtime/JIT-Sprachen</h3>
<figure class="chart"><div class="chart-host" data-chart="boxplot" data-set="unoptimized" data-group="runtime" data-include-ref="goose"></div>
<figcaption>Unoptimierte Runtime/JIT-Fassungen (Python JIT, JavaScript/Node.js) mit Goose (unoptimiert) als Referenz. Bezug: 1× = schnellste unoptimierte Runtime/JIT-Variante je Benchmark.</figcaption></figure>
<h3>Optimierte Fassungen – Native/kompilierte Sprachen</h3>
<figure class="chart"><div class="chart-host" data-chart="boxplot" data-set="optimized" data-group="native"></div>
<figcaption>Optimierte native/kompilierte Fassungen (C, C++, Rust, Blood, Goose, Go, C#). Bezug: 1× = schnellste unoptimierte Variante der Gruppe je Benchmark; Werte unter 1× sind schneller.</figcaption></figure>
<h3>Optimierte Fassungen – Runtime/JIT-Sprachen</h3>
<figure class="chart"><div class="chart-host" data-chart="boxplot" data-set="optimized" data-group="runtime" data-include-ref="goose"></div>
<figcaption>Optimierte Runtime/JIT-Fassungen (Python optimiert, JavaScript optimiert) mit Goose (unoptimiert) als Referenz. Bezug: 1× = schnellste unoptimierte Runtime/JIT-Fassung je Benchmark.</figcaption></figure>
<h3>Schnellste Fassung je Sprache – Native/kompilierte Sprachen</h3>
<figure class="chart"><div class="chart-host" data-chart="boxplot" data-set="best" data-group="native"></div>
<figcaption>Je Sprache und Benchmark wird die schnellere Fassung aus Original und optimiert gewählt (Blood (unoptimiert) aus dem separaten Blood-0.0.30-Neubau). Bezug: 1× = schnellste unoptimierte native/kompilierte Fassung je Benchmark.</figcaption></figure>
<h3>Schnellste Fassung je Sprache – Runtime/JIT-Sprachen</h3>
<figure class="chart"><div class="chart-host" data-chart="boxplot" data-set="best" data-group="runtime" data-include-ref="goose"></div>
<figcaption>Schnellste Fassung je Sprache (Python, JavaScript) mit Goose (unoptimiert) als Referenz. Bezug: 1× = schnellste unoptimierte Runtime/JIT-Fassung je Benchmark.</figcaption></figure>
<p class="note">Alle Boxplots sind zusätzlich nach nativen/kompilierten Sprachen und Runtime/JIT-Sprachen getrennt
und nutzen je Gruppe den Bezug 1× = schnellste unoptimierte Fassung derselben Gruppe je Benchmark; Werte unter 1× sind
schneller als diese. Die unoptimierte Blood-Fassung stammt aus dem separaten Neubau mit Blood 0.0.30
(<code>{E(BLOOD_ORIG["file"])}</code>); die historische Ausgangsmessung steht unverändert in Messreihe 01
(<code>bench_results_baseline.json</code>). Alle übrigen Werte stammen aus Messreihe {last_num}.</p>
<p><a href="serie-{last_num:02d}-{last["slug"]}.html">Zur vollständigen Messreihe {last_num} mit allen Tabellen und Diagrammen →</a></p>
</section>

<section id="codezeilen">
<h2>Codezeilen je Lösung (ohne Leerzeilen)</h2>
<p>Nicht-leere Zeilen der jeweiligen Programmquelle je Benchmark und Variante; Kommentare zählen mit,
Leerzeilen nicht. Gemeinsame Hilfsdateien, Build-Wrapper und externe Bibliotheken werden nicht mitgezählt.
Die Zeilen werden bei jedem Messlauf ermittelt und im jeweiligen Ergebnis-JSON gespeichert
(<code>code_lines</code>); die Tabelle zeigt den Stand der aktuellen Messreihe {last_num}.</p>
<figure class="chart"><div class="chart-host" data-chart="code-lines" data-series="{last_num}"></div>
<figcaption>Codezeilen (ohne Leerzeilen) je Benchmark und Variante; dunklere Zellen bedeuten mehr Zeilen.
Die untere Zeile zeigt die Summe je Variante.</figcaption></figure>
{code_lines_table(vs, cl_last)}
<p class="muted small">Summe je Variante: siehe Spalte „Codezeilen (Summe)“ in der Tabelle zum Gesamtstand.
Jede Messreihen-Seite zeigt ihre eigenen, im Ergebnis-JSON gespeicherten Codezeilen.</p>
</section>
{scaling_html()}
{compiler_html()}
{goose_compare_html()}
{matrix_html()}

<section id="entwicklung">
<h2>Entwicklung über alle Messreihen</h2>
<p>Summe der Mittelwerte über die zehn Benchmarks je Messreihe. Varianten erscheinen erst ab der Messreihe, in der sie
erstmals mitgemessen wurden; durchgezogene Linien sind optimierte Fassungen, gestrichelte die Originale bzw. Blood.
Die Messreihen wurden nacheinander auf derselben Maschine erstellt; kleine Sprünge zwischen Reihen liegen auch an der
Streuung der Messungen.</p>
<h3>Laufzeit – Native/kompilierte Sprachen</h3>
<figure class="chart"><div class="chart-host" data-chart="development" data-metric="time" data-group="native"></div>
<figcaption>Summe der Ø-Laufzeiten in Sekunden je Messreihe (native/kompilierte Sprachen, logarithmische y-Achse).</figcaption></figure>
<h3>Laufzeit – Runtime/JIT-Sprachen (Python, JavaScript)</h3>
<figure class="chart"><div class="chart-host" data-chart="development" data-metric="time" data-group="runtime" data-include-ref="goose"></div>
<figcaption>Summe der Ø-Laufzeiten in Sekunden je Messreihe (Runtime/JIT-Sprachen, logarithmische y-Achse; Goose als Referenz).</figcaption></figure>
<h3>Speicher – Native/kompilierte Sprachen</h3>
<figure class="chart"><div class="chart-host" data-chart="development" data-metric="rss" data-group="native"></div>
<figcaption>Summe des Ø-Peak-RSS in MiB je Messreihe (native/kompilierte Sprachen, logarithmische y-Achse).</figcaption></figure>
<h3>Speicher – Runtime/JIT-Sprachen (Python, JavaScript)</h3>
<figure class="chart"><div class="chart-host" data-chart="development" data-metric="rss" data-group="runtime" data-include-ref="goose"></div>
<figcaption>Summe des Ø-Peak-RSS in MiB je Messreihe (Runtime/JIT-Sprachen, logarithmische y-Achse; Goose als Referenz).</figcaption></figure>
</section>

<section id="messreihen">
<h2>Alle Messreihen</h2>
<div class="series-grid">
{"".join(scards)}
</div>
</section>

{manifest_html()}

<section id="methodik">
<h2>Messumgebung und Methodik</h2>
<ul>
<li><strong>CPU:</strong> AMD Ryzen 5 5500, 6 Kerne / 12 Threads</li>
<li><strong>System:</strong> Linux 7.4.0-6-cachyos x86_64</li>
<li><strong>Laufzeit:</strong> Wall-Clock-Zeit; <strong>Speicher:</strong> Peak RSS (<code>wait4</code> / <code>ru_maxrss</code>, in MiB) bzw. aggregierte PSS-Summe über den Prozessbaum bei Python-Multiprocessing (5 Läufe je Test, <code>sources/support/python/measure_tree_rss.py</code>)</li>
<li><strong>Umfang:</strong> je Programm 5 Läufe je Messreihe, Reihenfolge der Varianten rotierend; <code>stdout</code> und <code>stderr</code> nach <code>/dev/null</code></li>
<li><strong>Codezeilen:</strong> Nicht-leere Zeilen der jeweiligen Programmquelle (Kommentare zählen mit, Leerzeilen nicht); gemeinsame Hilfsdateien, Build-Wrapper und externe Bibliotheken werden nicht gezählt; ältere Messreihen wurden aus dem heutigen Quellstand ergänzt und sind daher keine historisch exakte LOC-Messung. Fallbacks nutzen die tatsächlich gebaute Datei (z. B. C++ <code>nbody</code> aus <code>sources/cpp/</code>, Go <code>pidigits</code> aus <code>sources/go/</code>). Die Messskripte (<code>run_bench_all.py</code>, <code>run_bench.py</code>, <code>run_bench_rustopt.py</code>) ermitteln die Codezeilen bei jedem Lauf und speichern sie im Ergebnis-JSON unter <code>code_lines</code>; für Messreihen vor Einführung wurden sie aus dem aktuellen Quellstand ergänzt.</li>
<li><strong>Eingaben:</strong> <code>knucleotide</code> mit <code>fasta 25000000</code>, <code>regexredux</code> mit <code>fasta 5000000</code>, <code>revcomp</code> mit <code>fasta 10000000</code>; übrige Benchmarks mit ihren Standardargumenten (21, 12, 25000000, 16000, 50000000, 10000, 5500)</li>
<li><strong>Prüfung:</strong> Die Ausgaben werden per SHA-256 byteweise verglichen; bei neuen Messläufen erfasst der Aufwärmlauf den Hash direkt und speichert ihn unter <code>output_sha256</code> / <code>output_verified</code>, Referenzprüfsummen in <code>output_verification.json</code> (<code>verify_outputs.py</code> für manuelle Vollprüfungen). Ausnahme: das unoptimierte C++ <code>mandelbrot</code> rundet die Höhe auf ein Vielfaches der Thread-Anzahl.</li>
<li><strong>Streuung:</strong> Je Programm 5 Läufe, Mittelwert; alle Einzelwerte stehen in den Rohdaten-JSONs. Die 95-%-Konfidenzintervalle (Mittelwert ± 1,96·s/√n) werden aus den Einzelwerten berechnet und im Ergebnis-JSON unter <code>stats</code> gespeichert; auf der Website erscheinen sie als Fehlerbalken in den Benchmark-Diagrammen und als ±-Angaben in den Mittelwerttabellen. Auffällige Ausreißer wurden nach einem Aufwärmlauf automatisch nachgemessen; zwei weiterhin stark streuende Tests (<code>sources/c_opt/spectralnorm</code>, <code>sources/cpp/binarytrees</code>) wurden mit 15 Läufen gemessen. Kleine Unterschiede unter etwa 5 % sind angesichts der beobachteten Streuung nicht als gesichert zu werten. Bei den Multiprocessing-Varianten der Python-Programme wurde der Speicher als aggregierte PSS-Summe über den gesamten Prozessbaum gemessen (fünf Läufe je Test, <code>sources/support/python/measure_tree_rss.py</code>).</li>
<li><strong>Bootstrap &amp; Regressionen:</strong> Zusätzlich zum analytischen 95-%-CI (Mittelwert ± 1,96·s/√n) wird ein Bootstrap-95-%-CI (1000 Resamples) unter <code>stats</code> gespeichert. <code>compare_results.py</code> vergleicht zwei Ergebnis-JSONs je Variante/Benchmark und markiert Regressionen bzw. Verbesserungen außerhalb des 95-%-Bootstrap-CI und oberhalb einer prozentualen Schwelle.</li>
<li><strong>Messumgebung/CPU-Zeit:</strong> CPU-Modell, Temperatur, MHz, Boost, Governor, Last, Kernel, Affinität und Startaufwand je Laufzeitumgebung werden unter <code>environment</code> erfasst; optional lässt sich die CPU-Affinität über <code>BENCH_CPU_AFFINITY</code> (taskset) setzen. <code>bench_runner</code> liefert zusätzlich User-/System-CPU-Zeit (getrusage), <code>measure_instructions()</code> nutzt <code>perf stat</code> für Instruktionszahlen. Tests unter 50 ms werden automatisch bis auf 15 Läufe verlängert. cgroup-v2-<code>memory.peak</code> wird erkannt, ist in dieser Umgebung aber nicht freigegeben; daher bleibt die PSS-Prozessbaum-Messung der Fallback.</li>
<li><strong>Skalierung und Compilervergleich:</strong> <code>run_scaling.py</code> misst ausgewählte Benchmarks über mehrere Eingabegrößen (Skalierungskurven auf der Startseite und <code>scaling_results.json</code>); <code>run_compiler_comparison.py</code> vergleicht GCC und Clang für C Original/optimiert (<code>compiler_comparison.json</code>).</li>
<li><strong>Web-Werkzeuge:</strong> Tabellen sind sortierbar; Benchmark-Filter (allgemein/benchmark-spezifisch), CI-Schalter, Fallback-Markierung, CSV-Export, Streudiagramm der Einzelwerte, interaktive Skalierungskurven, Optimierungsmatrix und Manifest-Tabelle sind integriert. Diagramme (Summen, Benchmark-Diagramme, Boxplots, Entwicklung, Skalierung und Einzelwerte) sind nach nativen/kompilierten Sprachen und Runtime/JIT-Sprachen (Python, JavaScript) getrennt; die Tabellen bleiben vollständig. Die Matrix (<code>optimization_matrix.json</code>) markiert jede Zelle als Original, allgemein, benchmark-spezifisch oder Fallback.</li>
<li><strong>Reproduzierbarkeit:</strong> <code>make bench</code> bzw. <code>bench_pipeline.py --all</code> orchestriert bauen, messen, verifizieren, JIT/Scaling/Compiler-Messungen, Website, Bericht und Manifest (<code>measurement_manifest.json</code> mit Git-Commit, Toolchain-/Bibliotheksversionen und SHA-256 der Rohdaten).</li>
<li><strong>Einordnung der Optimierungen:</strong> Einige optimierte Varianten sind unveränderte Quellen/Fallbacks oder nutzen nur Build-Flags (u. a. C <code>nbody</code>/<code>pidigits</code>, Rust <code>mandelbrot</code>/<code>nbody</code>, C++ <code>nbody</code>, Go <code>pidigits</code>, Python <code>pidigits</code>/<code>regexredux</code>/<code>revcomp</code>, JavaScript <code>fannkuchredux</code>/<code>pidigits</code>). Die LCG-Perioden- und Single-Pass-Verfahren in <code>fasta</code>/<code>knucleotide</code> sind auf die Benchmark-Eingaben zugeschnitten (byteweise identische Ausgaben, keine allgemeine Beschleunigung).</li>
<li><strong>C#-Locale:</strong> C# wird mit <code>LC_ALL=C</code> gestartet, damit es Dezimalpunkte statt Kommas ausgibt.</li>
<li><strong>Goose 2026.6:</strong> Die zehn Benchmark-Programme wurden neu in Goose geschrieben (<code>sources/goose/</code>, Compiler v2026.6) und mit <code>goose build --cc gcc</code> gebaut (<code>build_goose.sh</code>). Die Goose-Fassungen sind unoptimierte Original-Implementierungen; ihre Ausgaben sind byteweise mit den übrigen Varianten identisch.</li>
<li><strong>Goose optimiert:</strong> <code>sources/goose_opt/</code> enthält die optimierten Goose-Programme, gebaut mit <code>build_goose_opt.sh</code> über <code>sources/goose_opt/goose_cc.sh</code> (Clang 23.1.7, <code>-O3 -march=native</code>). Maßnahmen: Thread-Worker für <code>binarytrees</code>, <code>fannkuchredux</code>, <code>mandelbrot</code> und <code>spectralnorm</code>; LCG-Periodenblöcke in <code>fasta</code>; Tabellen-/Chunk-Optimierungen in <code>knucleotide</code> und <code>revcomp</code>; 8-Mer-Tabelle plus direkte Ersatzlängenberechnung in <code>regexredux</code>; schlankere Big-Integer-Operationen in <code>pidigits</code>; <code>nbody</code> nutzt unveränderten Goose-Quellcode mit optimierten Build-Flags (Fallback). Alle Ausgaben bleiben byteweise identisch; nicht reproduzierbar schnellere Änderungen werden verworfen.</li>
<li><strong>Python (JIT):</strong> CPython 3.14.7 (uv-Build) mit <code>PYTHON_JIT=1</code> und <code>-OO</code>. <code>sources/support/python/run_fork.py</code> stellt <code>multiprocessing</code> auf <code>fork</code> um, wie es unter Python 3.13 der Fall war; Python 3.14 würde sonst <code>forkserver</code> verwenden, womit die Programme nicht laufen.</li>
<li><strong>Python-JIT-Prüfung:</strong> Der Build ist mit <code>--enable-experimental-jit=yes-off</code> gebaut; die Wrapper setzen <code>PYTHON_JIT=1</code>. <code>sources/support/python/check_jit.py</code> bestätigt <code>sys._jit.is_enabled() == True</code> und eine neu angelegte ausführbare JIT-Seite. <code>sources/support/python/verify_jit_benchmarks.py</code> prüft je optimiertem Programm die JIT-Codeerzeugung (<code>jit_verification.json</code>): 9 von 10 Programme erzeugen eine JIT-Seite, <code>knucleotide</code> nicht (JIT aktiviert, aber Python-Anteil zu gering / C-Funktionen dominieren). Alle Programme liefen dafür mit den vollen Benchmark-Argumenten.</li>
<li><strong>JavaScript:</strong> Node.js v26.15.0; <code>pidigits</code> nutzt das npm-Modul <code>mpzjs</code> 0.7.1. <code>fasta.js</code> verwendet beim Schreiben in eine Pipe den Ausgabepuffer wieder (asynchrones <code>process.stdout.write</code>); mit umgeleitetem <code>stdout</code> (Datei bzw. <code>/dev/null</code> wie bei der Messung) ist die Ausgabe deterministisch und identisch zu den übrigen Varianten.</li>
<li><strong>Automatik:</strong> <code>run_bench_all.py</code> führt je neuem Test einen Aufwärmlauf aus, misst Tests mit max/min &gt; 1,25 automatisch bis zu 15-mal nach (Kennzahlen mean/median/stdev/95-%-CI unter <code>stats</code>) und speichert im Aufwärmlauf den SHA-256 der Ausgabe unter <code>output_sha256</code> / <code>output_verified</code>. CPU-Modell, -Temperatur, MHz, Boost-Status, Governor, Last, Kernel, Zeitstempel und Startaufwand stehen unter <code>environment</code>; die 95-%-KIs erscheinen als Fehlerbalken in den Benchmark-Diagrammen und als ±-Angaben in den Mittelwerttabellen. <code>verify_outputs.py</code> bleibt für manuelle Vollprüfungen.</li>
<li><strong>Inkrementelle Messung:</strong> Die Messskripte (<code>run_bench_all.py</code>, <code>bench_cache.py</code>) messen einen Test nur neu, wenn sich Quellcode, Compiler-/Interpreter-Version oder die Version einer verwendeten Bibliothek geändert hat; sonst übernehmen sie die bisherigen Werte. Von den 130 Tests aus Messreihe 13 gingen 109 unverändert ein, 21 wurden wegen Quellcode-/Build-Änderungen neu gemessen; dazu kamen die 20 Tests der neuen Varianten <code>python_opt</code> und <code>javascript_opt</code>.</li>
<li><strong>PGO</strong> wurde bei keiner Variante verwendet.</li>
</ul>
<h3>Compiler und Werkzeuge</h3>
<div class="table-wrap"><table><thead><tr><th>Werkzeug</th><th class="num">Version</th><th style="text-align:left">Verwendung</th></tr></thead><tbody>{comp_rows}</tbody></table></div>
<details><summary>Build-Einstellungen der Varianten</summary>
<div class="table-wrap"><table><thead><tr><th>Variante</th><th style="text-align:left">Einstellungen</th></tr></thead><tbody>{build_rows}</tbody></table></div>
</details>
<details><summary>Bewertung: allgemeine vs. benchmark-spezifische Optimierungen</summary>
<p>Benchmark-spezifisch: <code>fasta</code> (LCG-Periode/Periodenblöcke) und <code>knucleotide</code> (feste Queries/Single-Pass, Python-Bilanzgleichungen, JavaScript-Prefix-State-Machine). Allgemein: Parallelisierung, SIMD, Speicherlayout, Compilerflags und FFI in den übrigen Benchmarks. Unveränderte Quelle/Fallback: C <code>nbody</code>/<code>pidigits</code>, Rust <code>mandelbrot</code>/<code>nbody</code>, C++ <code>nbody</code>, Go <code>pidigits</code>, Python <code>pidigits</code>/<code>regexredux</code>/<code>revcomp</code>, JavaScript <code>fannkuchredux</code>/<code>pidigits</code>. Die Benchmark-spezifischen Verfahren sind für die Benchmark-Eingaben byteweise geprüft, aber keine allgemeinen Beschleunigungen.</p>
</details>
<details><summary>Bibliotheken</summary>
<div class="table-wrap"><table><thead><tr><th>Bibliothek</th><th>Version</th><th style="text-align:left">Verwendung</th></tr></thead><tbody>{lib_rows}</tbody></table></div>
</details>
</section>

<section id="quellen">
<h2>Quellen und Repositories</h2>
<ul>
<li><a href="../sources/support/rust_repo/README.md"><code>sources/support/rust_repo/</code></a> – eigenständiges Git-Repository mit den Rust-Programmen:
  <code>original/</code> und <code>optimized/</code> als getrennte Cargo-Workspaces, dazu <code>build.sh</code>, README und
  Lizenz. Die unveränderten Quellen liegen außerdem in <code>sources/rust/</code>, die optimierten in <code>sources/rust_opt/</code>.</li>
<li><code>sources/blood/</code> – optimierte Blood-Fassung (Runde 3);
  <a href="../sources/blood_orig/HERKUNFT.txt"><code>sources/blood_orig/</code></a> – rekonstruierte unoptimierte Blood-Quellen der
  Ausgangsmessung (zehn Benchmarks, <code>common.blood</code>, <code>package.blood</code>, <code>package.lock</code>);
  Herkunft und Prüfung stehen in <code>sources/blood_orig/HERKUNFT.txt</code>.</li>
<li>Originale und optimierte Fassungen der übrigen Sprachen: <code>sources/c/</code> und <code>sources/c_opt/</code>,
  <code>sources/cpp/</code> und <code>sources/cpp_opt/</code>, <code>sources/go/</code> und <code>sources/go_opt/</code>,
  <code>sources/rust/</code> und <code>sources/rust_opt/</code>, <code>sources/csharp/</code> und <code>sources/csharp_opt/</code>;
  Bau-Skripte <code>build_*.sh</code> im Projektordner.</li>
<li>Python- und JavaScript-Quellen: <code>sources/python/</code> (Python 3, Wrapper <code>build_python.sh</code>,
  Starthelfer <code>sources/support/python/run_fork.py</code>) und <code>sources/javascript/</code> (Node.js, Wrapper
  <code>build_javascript.sh</code>, <code>package.json</code> mit <code>mpzjs</code>). Beide werden unverändert
  als Benchmarks-Game-Programme gemessen. Die optimierten Fassungen liegen in <code>sources/python_opt/</code> und
  <code>sources/javascript_opt/</code> (Wrapper <code>build_python_opt.sh</code> / <code>build_javascript_opt.sh</code>,
  jeweils mit <code>README.md</code> mit den Maßnahmen und Ausnahmen).</li>
<li>Ergebnisbericht: <a href="../docs/benchmark_results.html"><code>benchmark_results.html</code></a>
  (AsciiDoc-Quelle <code>docs/benchmark_results.adoc</code>) und
  <a href="../docs/BENUTZERHANDBUCH.html"><code>BENUTZERHANDBUCH.html</code></a>
  (AsciiDoc-Quelle <code>docs/BENUTZERHANDBUCH.adoc</code>).</li>
<li>Blood-Neubau mit 0.0.30: <a href="assets/data/blood_orig_0030_results.json"><code>blood_orig_0030_results.json</code></a>
  (unoptimierte Fassung, separat gemessen; die historische Ausgangsmessung bleibt in Messreihe 01).</li>
</ul>
</section>

<section id="rohdaten">
<h2>Rohdaten</h2>
<p class="small muted">Kopien aller JSON-Dateien liegen unter <code>results/assets/data/</code>.</p>
<ul class="small">{"".join(data_links)}</ul>
</section>
</main>"""
    (OUT / "index.html").write_text(page("Übersicht", body), encoding="utf-8")


def dump_site_data(series):
    """Schreibt window.BENCH_SITE fuer den JS-Renderer."""
    labels = dict(LABEL)
    labels["blood_orig"] = "Blood"
    colors = dict(COLORS)
    colors["blood_orig"] = "#f4b6b4"
    latest = series[-1]["data"]
    unopt_versions = ["c", "cpp", "rust", "goose", "go", "csharp", "python_jit", "javascript"]
    unopt_best = {}
    for b in BENCH:
        cands = [T(latest, v, b) for v in unopt_versions]
        cands.append(BLOOD_ORIG["timings"][b])
        unopt_best[b] = min(cands)
    opt_versions = ["c_opt", "cpp_opt", "rust_opt", "blood", "goose_opt", "go_opt",
                    "csharp_opt", "python_opt", "javascript_opt"]
    opt_factors = {v: {b: T(latest, v, b) / unopt_best[b] for b in BENCH} for v in opt_versions}
    out = {
        "benchmarks": BENCH,
        "variants": SITE_ORDER,
        "labels": labels,
        "labelsEn": LABEL_EN,
        "short": SHORT,
        "shortEn": SHORT_EN,
        "colors": colors,
        "originals": sorted(ORIGINALS | {"blood_orig"}),
        "bloodOriginal": {
            "file": BLOOD_ORIG["file"],
            "time": {b: BLOOD_ORIG["timings"][b] for b in BENCH},
        },
        "series": [],
        "boxplots": {
            "unoptimized": {
                "versions": ["c", "cpp", "rust", "blood_orig", "goose", "go", "csharp", "python_jit", "javascript"],
                "labels": ["C\nOriginal", "C++\nOriginal", "Rust\nOriginal", "Blood", "Goose\nOriginal", "Go\nOriginal", "C#\nOriginal", "Python\nJIT", "JavaScript\nNode.js"],
                "title": "Laufzeitunterschiede: unoptimierte Fassungen",
                "ylabel": "Laufzeit im Verhältnis zur schnellsten unoptimierten Variante (logarithmisch)",
                "labelFrom": 10.0,
                "ticks": [1, 1.5, 3, 6, 12, 24, 48, 96, 192, 384, 768],
            },
            "optimized": {
                "versions": ["c_opt", "cpp_opt", "rust_opt", "blood", "goose_opt", "go_opt", "csharp_opt", "python_opt", "javascript_opt"],
                "labels": ["C\noptimiert", "C++\noptimiert", "Rust\noptimiert", "Blood\noptimiert", "Goose\noptimiert", "Go\noptimiert", "C#\noptimiert", "Python\noptimiert", "JavaScript\noptimiert"],
                "title": "Laufzeitunterschiede: optimierte Fassungen (relativ zur schnellsten unoptimierten)",
                "ylabel": "Laufzeit im Verhältnis zur schnellsten unoptimierten Fassung je Benchmark (logarithmisch)",
                "labelFrom": 10.0,
                "ticks": [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500],
                "factors": opt_factors,
            },
        },
    }
    for s in series:
        d = s["data"]
        vs = d["versions"]
        cl = series_code_lines(d)
        stdata = series_stats(d)
        def ci_map(kind):
            mp = {}
            for v in vs:
                mp[v] = {}
                for b in BENCH:
                    e = stdata.get(kind, {}).get(v, {}).get(b)
                    mp[v][b] = max(0.0, e["ci95_high"] - e["mean"]) if e else 0.0
            return mp
        refs = s["data"].get("ref_variants", [])
        out["series"].append({
            "num": s["num"], "slug": s["slug"], "title": s["title"], "short": s["short"],
            "date": s["date"], "file": s["file"], "variants": vs,
            "titleEn": SERIES_EN.get(s["num"], (s["title"], s["short"]))[0],
            "shortEn": SERIES_EN.get(s["num"], (s["title"], s["short"]))[1],
            "refVariants": refs,
            "measuredVariants": [v for v in vs if v not in refs],
            "time": {v: {b: T(d, v, b) for b in BENCH} for v in vs},
            "rss": {v: {b: R(d, v, b) for b in BENCH} for v in vs},
            "ci95": {"time": ci_map("timings"), "rss": ci_map("rss_mib")},
            "timingsRaw": {v: {b: list(d["timings"][v][b]) for b in BENCH} for v in vs},
            "rssRaw": {v: {b: [x / 1024.0 for x in d["rss_kb"][v][b]] for b in BENCH} for v in vs},
            "codeLines": {v: {b: cl[v]["benchmarks"][b] for b in BENCH} for v in vs},
        })
    out["bestBoxplot"] = best_boxplot_data(series[-1]["data"], BLOOD_ORIG)
    for bkey, bcfg in out["boxplots"].items():
        bcfg["titleEn"] = _en_box_text(bcfg["title"])
        bcfg["ylabelEn"] = _en_box_text(bcfg["ylabel"])
        bcfg["labelsEn"] = [_en_box_text(x) for x in bcfg["labels"]]
    bb = out["bestBoxplot"]
    bb["titleEn"] = _en_box_text(bb["title"])
    bb["ylabelEn"] = _en_box_text(bb["ylabel"])
    bb["labelsEn"] = [_en_box_text(x) for x in bb["labels"]]
    bb["namesEn"] = [_en_box_text(x) for x in bb["names"]]
    bb["choiceEn"] = {k: {b: _en_box_text(v) for b, v in dct.items()} for k, dct in bb.get("choice", {}).items()}
    out["scaling"] = SCALING
    out["matrix"] = MATRIX
    out["compileTimes"] = COMPILE_TIMES
    out["outputTokens"] = OUTPUT_TOKENS
    out["extraMetrics"] = EXTRA_METRICS
    out["parallelism"] = PARALLELISM
    out["parallelScaling"] = PARALLEL_SCALING
    out["energy"] = ENERGY
    out["compiler"] = COMPILER
    out["gooseCompiler"] = GOOSE_COMPILER
    out["insights"] = INSIGHTS
    (OUT / "assets" / "site-data.js").write_text(
        "window.BENCH_SITE = " + json.dumps(out, ensure_ascii=False) + ";\n", encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    DATA.mkdir(parents=True)
    (OUT / "assets" / "style.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    shutil.copy2(ROOT / "scripts" / "site_charts.js", OUT / "assets" / "charts.js")
    series = load_series()

    # Rohdaten-Kopien
    for f in sorted((ROOT / "data").glob("bench_results*.json")):
        shutil.copy2(f, DATA / f.name)
    for name in ("scaling_results.json", "compiler_comparison.json", "goose_compiler_comparison.json",
                 "goose_significance.json", "measurement_manifest.json",
                 "optimization_matrix.json", "code_lines.json", "jit_verification.json",
                 "output_verification.json", "rss_tree_verification.json", "blood_orig_0030_results.json",
                 "compile_times.json", "output_tokens.json", "extra_metrics.json", "parallelism.json",
                 "parallel_scaling.json", "energy_results.json", "extended_metrics.json",
                 "binary_metrics.json", "compile_breakdown.json", "hw_counters.json",
                 "thermal_results.json", "llm_results.json", "insights.json"):
        f = ROOT / "data" / name
        if f.exists():
            shutil.copy2(f, DATA / f.name)
    dump_site_data(series)

    for s in series:
        build_series_page(s, series, OUT)
    build_index(series)
    # Alias result.html (identischer Inhalt wie index.html, gleiche relativen Assets)
    shutil.copy2(OUT / "index.html", OUT / "result.html")
    (OUT / "README.md").write_text('# Language Benchmark Results – C, C++, Rust, Go, C#, Blood, Goose, Python, JavaScript\n\n**Repository / website:** <https://github.com/Niheb/Computer-Language-Benchmarks/>\n\nStatic, bilingual benchmark results website comparing ten standard **Computer Language Benchmarks Game** tasks across nine language ecosystems:\n\n- **C** (GCC)\n- **C++** (g++)\n- **Rust**\n- **Go**\n- **C#** (.NET Native AOT)\n- **Blood**\n- **Goose** (2026.6)\n- **Python 3.14** (experimental JIT)\n- **JavaScript** (Node.js)\n\nEach language is included in an unoptimized and an optimized version; the reconstructed unoptimized Blood reference (`blood_orig`) is included separately.\n\n## Start the website\n\nOpen the HTML files directly in a modern browser – no web server or build step is required.\n\n- **English version:** [`index.en.html`](index.en.html) (identical alias: [`result.en.html`](result.en.html))\n- **German version:** [`index.html`](index.html) (identical alias: [`result.html`](result.html))\n\nAll pages have a **Deutsch / English** language switcher in the upper-right corner. Keep the `assets/` directory next to the HTML files; styles, the JavaScript chart renderer and raw measurement data are loaded from there.\n\nFor **GitHub Pages**, publish this directory as the site root. The German overview (`index.html`) is served by default; the English version is available at `index.en.html`, and the language switcher connects both versions.\n\n## Benchmarks\n\nAll variants are measured on the same ten tasks:\n\n`binarytrees`, `fannkuchredux`, `fasta`, `knucleotide`, `mandelbrot`, `nbody`, `pidigits`, `regexredux`, `revcomp`, `spectralnorm`.\n\n## What the site shows\n\n- **14 measurement series** from the baseline measurement through all optimization rounds to the current overall standings\n- runtime and peak memory (RSS/PSS) per benchmark, including confidence intervals and individual runs\n- output verification via SHA-256\n- optimization matrix (original, general, benchmark-specific, fallback)\n- compile times, incremental rebuild times, output-token counts, time-to-result and Pareto view\n- scaling across input sizes and multicore scaling (1, 2, 4, 6 and 12 logical CPUs)\n- compiler comparison (GCC vs. Clang) and Goose source-code vs. compiler comparison\n- parallelism efficiency, energy / performance per watt, hardware counters (`perf stat`), thermal behavior, binary size and cold-start latency\n- interactive weighted score, significance matrix, equivalence tests (TOST), winner/specialist matrix, ranking sensitivity, correlations, complexity exponents and code-quality/safety profile\n- LLM generation benchmark status/harness\n\nThe charts are rendered client-side as SVG by `assets/charts.js`; no external chart libraries are used.\n\n## Measurement environment\n\nMeasurements were collected on an **AMD Ryzen 5 5500** (6 cores / 12 threads) running Linux. Timings use five runs per benchmark and rotating variant order, with warm-up runs, automatic re-measurement of outliers, and 95 % confidence intervals. The scripts, build tools and benchmark sources are not part of this results-only publication.\n\n## Repository scope\n\nThis publication contains only the generated results website:\n\n- `index.html`, `result.html` and the 14 `serie-*.html` pages (German)\n- matching `*.en.html` pages (English)\n- `assets/` with styles, chart JavaScript, `site-data.js` and raw JSON data under `assets/data/`\n- `readme.txt` with quick-start instructions\n\nLinks to files outside this folder (for example `../docs/benchmark_results.html`, `../docs/BENUTZERHANDBUCH.html` or source repositories) refer to the full project and may not resolve in this results-only repository.\n\n## Credits and license\n\nThe benchmark programs and tasks are based on the [Computer Language Benchmarks Game](https://benchmarksgame-team.pages.debian.net/benchmarksgame/index.html) (3-Clause BSD License). Sources and individual build notes are documented in the full project.\n', encoding="utf-8")
    (OUT / "readme.txt").write_text(
        "Language Benchmark Results - English Version\n"
        "============================================\n\n"
        "Repository / website: https://github.com/Niheb/Computer-Language-Benchmarks/\n\n"
        "To start the English version in your browser, open:\n\n"
        "    results/index.en.html\n\n"
        "(You can also open results/result.en.html; it is an identical copy of the English\n"
        "overview page.)\n\n"
        "The German version starts at:\n\n"
        "    results/index.html\n\n"
        "Open the HTML file directly in a modern browser (double-click it or use\n"
        "File > Open). No web server is required. Keep the results/assets/ directory\n"
        "next to the HTML files: styles, chart data and the JavaScript chart renderer\n"
        "are loaded from there.\n\n"
        "All result pages have a language switcher in the upper-right corner\n"
        "(\"Deutsch\" / \"English\"). The English overview links to the English versions of\n"
        "all measurement series (serie-*.en.html), the English report\n"
        "(../docs/benchmark_results.en.html) and the English user manual\n"
        "(../docs/BENUTZERHANDBUCH.en.html).\n",
        encoding="utf-8")
    # Sprachwaehler + englische Seiten, falls ein Uebersetzungskatalog vorliegt
    cat_path = ROOT / "data" / "i18n_en.json"
    if cat_path.exists():
        import i18n_site
        mapping = i18n_site.process_result_site(OUT, json.loads(cat_path.read_text(encoding="utf-8")))
        print("Englische Seiten geschrieben:", len(mapping))
    print("Website geschrieben nach", OUT)
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            print(f"  {p.relative_to(OUT)}  ({p.stat().st_size} Bytes)")


if __name__ == "__main__":
    main()

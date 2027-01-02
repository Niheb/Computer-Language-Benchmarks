#!/usr/bin/env python3
"""Berechnet erweiterte Auswertungen aus den vorhandenen Messdaten.

Erzeugt extended_metrics.json mit:
- significance_matrix: paarweise Bootstrap-Signifikanz der optimierten Varianten
- complexity: empirische Skalierungsexponenten aus scaling_results.json
- memory_efficiency: Performance pro Speicher (Zeit x RSS)
- reliability: Verifikations- und Fallback-Uebersicht
- toolchain: Toolchain-/Abhaengigkeitsmatrix je Sprache
- time_to_result: Compilezeit + Laufzeit
- code_quality: qualitatives Code-/Sicherheitsprofil inkl. roher Markerzaehlung
"""
import json
import math
import random
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build_results_site as site

BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
LANG_PAIRS = [
    ("Rust", "rust", "rust_opt"),
    ("Blood", "blood_orig", "blood"),
    ("C#", "csharp", "csharp_opt"),
    ("C", "c", "c_opt"),
    ("C++", "cpp", "cpp_opt"),
    ("Go", "go", "go_opt"),
    ("Goose", "goose", "goose_opt"),
    ("JavaScript", "javascript", "javascript_opt"),
    ("Python", "python_jit", "python_opt"),
]
OPT_VARIANTS = ["rust_opt", "blood", "csharp_opt", "c_opt", "cpp_opt", "go_opt", "goose_opt", "javascript_opt", "python_opt"]


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def boot_ratio(a, b, nboot=1500, seed=12345):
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
    series = site.load_series()
    d = series[-1]["data"]
    st = site.stats(d)
    cl = site.series_code_lines(d)

    # 1) Signifikanz-Matrix der optimierten Varianten
    sig_matrix = {"variants": OPT_VARIANTS, "cells": {}}
    for a in OPT_VARIANTS:
        for b in OPT_VARIANTS:
            if a == b:
                continue
            wins = losses = ns = 0
            speedups = []
            for bench in BENCH:
                ta = d["timings"][a][bench]
                tb = d["timings"][b][bench]
                ma, mb = mean(ta), mean(tb)
                speedups.append(mb / ma)  # >1 = a schneller als b
                lo, hi = boot_ratio(tb, ta)
                if lo is not None and lo > 1.0:
                    wins += 1
                elif hi is not None and hi < 1.0:
                    losses += 1
                else:
                    ns += 1
            geo = math.exp(sum(math.log(x) for x in speedups) / len(speedups))
            sig_matrix["cells"][f"{a}|{b}"] = {
                "wins": wins, "losses": losses, "not_significant": ns,
                "geo_speedup": geo,
            }

    # 2) Empirische Skalierungsexponenten (log-log-Steigung)
    scaling = json.loads((ROOT / "data" / "scaling_results.json").read_text())
    complexity = {"benchmarks": {}, "variants": {}}
    all_slopes = {}
    for bench, binfo in scaling["benchmarks"].items():
        pts = sorted(binfo["points"], key=lambda p: p["size"])
        per_variant = {}
        for v in OPT_VARIANTS:
            xs, ys = [], []
            for p in pts:
                ts = p.get("timings", {}).get(v) or []
                if ts and p["size"] > 0:
                    xs.append(math.log(float(p["size"])))
                    ys.append(math.log(mean(ts)))
            if len(xs) >= 2:
                xm, ym = mean(xs), mean(ys)
                den = sum((x - xm) ** 2 for x in xs)
                slope = sum((x - xm) * (y - ym) for x, y in zip(xs, ys)) / den if den > 0 else None
                per_variant[v] = slope
                all_slopes.setdefault(v, []).append(slope)
        complexity["benchmarks"][bench] = per_variant
    for v, sl in all_slopes.items():
        complexity["variants"][v] = statistics.median(sl)

    # 3) Performance pro Speicher
    mem_rows = []
    for v in d["versions"]:
        tsum = st[v]["tsum"]
        rsum = st[v]["rsum"]
        raw = 1.0 / (st[v]["geo"] * rsum) if rsum > 0 else 0.0
        mem_rows.append({"v": v, "time_s": tsum, "rss_mib": rsum, "time_x_rss": tsum * rsum,
                         "geo": st[v]["geo"], "raw": raw})
    best = max(r["raw"] for r in mem_rows) if mem_rows else 1.0
    for r in mem_rows:
        r["eff"] = r["raw"] / best * 100.0
    mem_rows.sort(key=lambda r: r["eff"], reverse=True)

    # 4) Zuverlaessigkeit / Verifikation / Fallbacks
    ov = json.loads((ROOT / "data" / "output_verification.json").read_text())
    matrix = json.loads((ROOT / "data" / "optimization_matrix.json").read_text())
    rel_rows = []
    for v in d["versions"]:
        verified = 0
        errs = 0
        for bench in BENCH:
            ok = None
            if v in d.get("output_verified", {}) and bench in d["output_verified"][v]:
                ok = bool(d["output_verified"][v][bench])
            elif bench in ov and v in ov[bench]:
                ok = ov[bench][v].get("status") == "ok"
            if ok:
                verified += 1
            else:
                errs += 1
        counts = {"original": 0, "general": 0, "benchmark_specific": 0, "fallback": 0}
        for bench in BENCH:
            val = matrix.get(bench, {}).get(v, "original")
            if val in counts:
                counts[val] += 1
        rel_rows.append({"v": v, "verified": verified, "total": len(BENCH), "errors": errs, **counts})

    # 5) Toolchain-/Abhaengigkeitsmatrix
    toolchain = [
        {"language": "C", "compiler": "gcc", "version": "16.2.1 20261122",
         "libraries": "OpenMP (libgomp), APR, GMP, PCRE2, libm, pthread",
         "runtime": "natives ELF-Binary", "build": "build_c.sh / build_c_opt.sh (gcc)"},
        {"language": "C++", "compiler": "g++", "version": "16.2.1 20261122",
         "libraries": "OpenMP, oneTBB, GMP/GMPXX, PCRE2, pthread, libstdc++",
         "runtime": "natives ELF-Binary", "build": "build_cpp.sh / build_cpp_opt.sh (g++)"},
        {"language": "Rust", "compiler": "rustc / cargo", "version": "1.101.0",
         "libraries": "Crates: rayon, num_cpus, pcre2-sys, futures, hashbrown, libc, …; System: GMP/PCRE2",
         "runtime": "natives ELF-Binary (Rust-Std statisch)", "build": "Cargo-Workspaces sources/rust / sources/rust_opt"},
        {"language": "Go", "compiler": "Go", "version": "1.27.5",
         "libraries": "cgo: GMP (pidigits), PCRE2 (regexredux); Modul github.com/GRbit/go-pcre@v1.0.0",
         "runtime": "natives ELF-Binary + C-Bibliotheken", "build": "go build (build_go.sh / build_go_opt.sh)"},
        {"language": "C#", "compiler": ".NET SDK (Native AOT)", "version": "11.0.101",
         "libraries": "GMP und PCRE2 per P/Invoke; keine NuGet-Pakete (DictionarySlim-Quellen)",
         "runtime": "Native-AOT-ELF (self-contained)", "build": "dotnet publish -r linux-x64 -c Release (Native AOT)"},
        {"language": "Blood", "compiler": "Blood", "version": "0.0.30 (#b47e811c)",
         "libraries": "GMP, PCRE2 (FFI); Blood-Standardbibliothek",
         "runtime": "natives ELF-Binary (Blood-Runtime)", "build": "blood build --release --opt 3"},
        {"language": "Goose", "compiler": "Goose", "version": "2026.6",
         "libraries": "Backend gcc 16.2.1 bzw. Clang 23.1.7; keine externen Laufzeitbibliotheken",
         "runtime": "natives ELF-Binary", "build": "goose build --cc gcc | sources/goose_opt/goose_cc.sh"},
        {"language": "Python", "compiler": "CPython (JIT)", "version": "3.14.7",
         "libraries": "Standardbibliothek (ctypes für GMP/PCRE2 in einzelnen Programmen)",
         "runtime": "CPython-Interpreter (PYTHON_JIT=1, -OO)", "build": "Wrapper-Skripte (kein Compile)"},
        {"language": "JavaScript", "compiler": "Node.js", "version": "v26.15.0",
         "libraries": "npm: mpzjs 0.7.1 (pidigits), System-GMP; sonst Standardbibliothek",
         "runtime": "Node.js-Runtime", "build": "Wrapper-Skripte (kein Compile)"},
    ]

    # 6) Time-to-Result
    ct = json.loads((ROOT / "data" / "compile_times.json").read_text())["variants"]
    ttr_rows = []
    for name, unopt, opt in LANG_PAIRS:
        comp = ct.get(opt, {}).get("median") if opt in ct else None
        run_s = st[opt]["tsum"]
        total = (comp or 0.0) + run_s
        ttr_rows.append({
            "language": name, "opt": opt, "compile_s": comp, "run_s": run_s,
            "total_s": total, "compile_share_pct": (comp or 0.0) / total * 100.0 if total > 0 else 0.0,
        })
    ttr_rows.sort(key=lambda r: r["total_s"])

    # 7) Code-Qualitaet / Sicherheitsprofil
    safety = {
        "C": ("manuell (malloc/free, keine GC)", "manuell/unsafe", "POSIX pthreads, OpenMP"),
        "C++": ("manuell (RAII, Smart Pointer, keine GC)", "manuell/unsafe", "OpenMP, oneTBB, pthreads"),
        "Rust": ("Ownership/Borrowing, kein GC", "speichersicher (unsafe nur punktuell)", "Rayon, std::thread"),
        "Go": ("Garbage Collector", "speichersicher", "Goroutinen, sync"),
        "C#": (".NET-GC (Native AOT), unsafe-Blöcke", "überwiegend sicher, unsafe/FFI möglich", "Threads, Tasks/Parallel"),
        "Blood": ("Ownership/Borrowing, kein GC", "speichersicher (FFI punktuell)", "std.tasks.PoolTasks"),
        "Goose": ("Goose-Runtime (Go-basiert)", "speichersicher", "Thread-Spawn (Goose)"),
        "Python": ("Tracing-GC + Reference Counting", "speichersicher", "multiprocessing"),
        "JavaScript": ("Garbage Collector (V8)", "speichersicher", "Single-Event-Loop (Worker Threads selten)"),
    }
    quality_rows = []
    for name, unopt, opt in LANG_PAIRS:
        unsafe_hits = 0
        ffi_hits = 0
        for bench in BENCH:
            try:
                src = site.code_lines.source_file(opt, bench).read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            if opt in ("rust_opt", "csharp_opt"):
                unsafe_hits += len(re.findall(r"\bunsafe\b", src))
            ffi_hits += len(re.findall(r"(?:DllImport|LibraryImport|@export|@cImport|import \"C\"|extern service|\bextern\s+fn|ctypes|CDLL|#cgo|cgo)", src))
        mem_model, safety_model, concurrency = safety.get(name, ("", "", ""))
        quality_rows.append({
            "language": name, "memory_model": mem_model, "safety": safety_model,
            "unsafe_hits": unsafe_hits, "ffi_hits": ffi_hits,
            "concurrency": concurrency, "code_lines": cl[opt]["total"],
            "tokens": site.OUTPUT_TOKENS.get("variants", {}).get(opt, {}).get("total"),
        })

    out = {
        "generated_at": "2027-01-01",
        "note": "Berechnet aus den aktuellen Messdaten (bench_results_python_js_opt.json, blood_orig_0030_results.json, scaling_results.json, compile_times.json, output_tokens.json, output_verification.json, optimization_matrix.json).",
        "significance_matrix": sig_matrix,
        "complexity": complexity,
        "memory_efficiency": mem_rows,
        "reliability": rel_rows,
        "toolchain": toolchain,
        "time_to_result": ttr_rows,
        "code_quality": quality_rows,
    }
    (ROOT / "data" / "extended_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("geschrieben: extended_metrics.json")
    print("significance matrix variants:", len(OPT_VARIANTS))
    print("toolchain rows:", len(toolchain), "memory rows:", len(mem_rows))


if __name__ == "__main__":
    main()
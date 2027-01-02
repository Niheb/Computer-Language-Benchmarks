#!/usr/bin/env python3
"""Zählt die Codezeilen (ohne Leerzeilen) der Programmlösungen je Benchmark und Variante.

Gezählt werden die nicht-leeren Zeilen der jeweiligen Programmquelle; Kommentare zählen mit.
Gemeinsame Hilfsdateien, Build-Wrapper und externe Bibliotheken werden nicht mitgezählt.
Fallbacks (z. B. cpp_opt/nbody -> sources/cpp/nbody.cpp, go_opt/pidigits -> sources/go/pidigits.go)
werden entsprechend den Build-Skripten aufgelöst.

Ausgabe: code_lines.json (für Website und Bericht).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]

VARIANTS = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt",
            "go", "go_opt", "blood", "blood_opt", "goose", "goose_opt", "csharp", "csharp_opt",
            "python_jit", "python_opt", "javascript", "javascript_opt"]

ORIG_DIR = {"c": "c", "cpp": "cpp", "rust": "rust", "go": "go",
            "csharp": "csharp", "python_jit": "python", "javascript": "javascript"}
ORIG_EXT = {"c": "c", "cpp": "cpp", "rust": "rs", "go": "go",
            "csharp": "cs", "python_jit": "py", "javascript": "js"}
OPT_EXT = {"c_opt": "c", "csharp_opt": "cs", "python_opt": "py", "javascript_opt": "js"}


def source_file(variant, bench):
    if variant == "rust":
        return ROOT / "sources" / "rust" / bench / f"{bench}.rs"
    if variant in ORIG_DIR:
        d, ext = ORIG_DIR[variant], ORIG_EXT[variant]
        p = ROOT / "sources" / d / f"{bench}.{ext}"
        if not p.exists():
            raise FileNotFoundError(p)
        return p
    if variant in OPT_EXT:
        p = ROOT / "sources" / variant / f"{bench}.{OPT_EXT[variant]}"
        if not p.exists():
            raise FileNotFoundError(p)
        return p
    if variant == "cpp_opt":
        p = ROOT / "sources" / "cpp_opt" / f"{bench}.cpp"
        if p.exists():
            return p
        # nbody uebernimmt das C++-Original (siehe build_cpp_opt.sh)
        return ROOT / "sources" / "cpp" / f"{bench}.cpp"
    if variant == "rust_opt":
        return ROOT / "sources" / "rust_opt" / bench / f"{bench}.rs"
    if variant == "go_opt":
        p = ROOT / "sources" / "go_opt" / f"{bench}.go"
        if p.exists():
            return p
        # pidigits uebernimmt das Go-Original (siehe build_go_opt.sh)
        return ROOT / "sources" / "go" / f"{bench}.go"
    if variant == "blood_opt":
        return ROOT / "sources" / "blood_opt" / f"{bench}.blood"
    if variant == "goose":
        return ROOT / "sources" / "goose" / f"{bench}.goose"
    if variant == "goose_opt":
        return ROOT / "sources" / "goose_opt" / f"{bench}.goose"
    if variant == "blood":
        return ROOT / "sources" / "blood" / f"{bench}.blood"
    raise KeyError(variant)


def count_lines(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    return sum(1 for line in text.splitlines() if line.strip())


def compute(variants=None, benchmarks=None):
    var_list = list(variants) if variants is not None else VARIANTS
    bench_list = list(benchmarks) if benchmarks is not None else BENCH
    variants = {}
    for v in var_list:
        per = {}
        files = {}
        for b in bench_list:
            p = source_file(v, b)
            per[b] = count_lines(p)
            files[b] = str(p.relative_to(ROOT))
        variants[v] = {
            "total": sum(per.values()),
            "benchmarks": per,
            "files": files,
        }
    return {
        "note": "Nicht-leere Zeilen der jeweiligen Programmquelle (Kommentare zaehlen mit, "
                "Leerzeilen nicht); gemeinsame Hilfsdateien und Bibliotheken nicht gezaehlt.",
        "benchmarks": BENCH,
        "variants": variants,
    }


def main():
    data = compute()
    (ROOT / "data" / "code_lines.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for v in VARIANTS:
        row = data["variants"][v]
        print(f"{v:15s} {row['total']:5d}  " +
              " ".join(f"{b[:4]}={row['benchmarks'][b]}" for b in BENCH))


if __name__ == "__main__":
    main()

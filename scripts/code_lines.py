#!/usr/bin/env python3
"""Zählt die Codezeilen (ohne Leerzeilen) der Programmlösungen je Benchmark und Variante.

Gezählt werden die nicht-leeren Zeilen der jeweiligen Programmquelle; Kommentare zählen mit.
Gemeinsame Hilfsdateien, Build-Wrapper und externe Bibliotheken werden nicht mitgezählt.
Fallbacks (z. B. cpp_opt/nbody -> cpp/nbody-gpp-0.cpp, go_opt/pidigits -> go/pidigits-go-4.go)
werden entsprechend den Build-Skripten aufgelöst.

Ausgabe: code_lines.json (für Website und Bericht).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]

VARIANTS = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt",
            "go", "go_opt", "blood", "goose", "goose_opt", "csharp", "csharp_opt",
            "python_jit", "python_opt", "javascript", "javascript_opt"]

ORIG_DIR = {"c": "c", "cpp": "cpp", "rust": "rust", "go": "go",
            "csharp": "csharp", "python_jit": "python", "javascript": "javascript"}
ORIG_EXT = {"c": "c", "cpp": "cpp", "rust": "rs", "go": "go",
            "csharp": "cs", "python_jit": "py", "javascript": "js"}
OPT_EXT = {"c_opt": "c", "csharp_opt": "cs", "python_opt": "py", "javascript_opt": "js"}


def source_file(variant, bench):
    if variant in ORIG_DIR:
        d, ext = ORIG_DIR[variant], ORIG_EXT[variant]
        found = sorted((ROOT / d).glob(f"{bench}-*.{ext}")) or \
                sorted((ROOT / d).glob(f"{bench}.*.{ext}"))
        if len(found) != 1:
            raise FileNotFoundError(f"Quelle fuer {variant}/{bench} nicht eindeutig: {found}")
        return found[0]
    if variant in OPT_EXT:
        p = ROOT / variant / f"{bench}.{OPT_EXT[variant]}"
        if not p.exists():
            raise FileNotFoundError(p)
        return p
    if variant == "cpp_opt":
        p = ROOT / "cpp_opt" / f"{bench}.cpp"
        if p.exists():
            return p
        # nbody uebernimmt das C++-Original (siehe build_cpp_opt.sh)
        return sorted((ROOT / "cpp").glob(f"{bench}-*.cpp"))[0]
    if variant == "rust_opt":
        return ROOT / "rust_opt" / bench / "src" / "main.rs"
    if variant == "go_opt":
        p = ROOT / "go_opt" / bench / "main.go"
        if p.exists():
            return p
        # pidigits uebernimmt das Go-Original (siehe build_go_opt.sh)
        return sorted((ROOT / "go").glob(f"{bench}-*.go"))[0]
    if variant == "blood":
        return ROOT / "blood" / f"{bench}.blood"
    if variant == "goose":
        return ROOT / "goose" / f"{bench}.goose"
    if variant == "goose_opt":
        return ROOT / "goose_opt" / f"{bench}.goose"
    if variant == "blood_orig":
        return ROOT / "blood_orig" / f"{bench}.blood"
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

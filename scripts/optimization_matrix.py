#!/usr/bin/env python3
"""Klassifiziert jede Zelle (Benchmark x Variante) als Original, allgemein,
benchmark-spezifisch oder Fallback und erzeugt JSON + AsciiDoc-Tabelle."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
ORIGINALS = ["c", "cpp", "rust", "go", "csharp", "python_jit", "javascript", "goose"]
OPT = ["c_opt", "cpp_opt", "rust_opt", "go_opt", "csharp_opt", "python_opt", "javascript_opt", "blood", "goose_opt"]
FALLBACK = {
    ("c_opt", "nbody"), ("c_opt", "pidigits"),
    ("rust_opt", "mandelbrot"), ("rust_opt", "nbody"),
    ("cpp_opt", "nbody"),
    ("go_opt", "pidigits"),
    ("python_opt", "pidigits"), ("python_opt", "regexredux"), ("python_opt", "revcomp"),
    ("javascript_opt", "fannkuchredux"), ("javascript_opt", "pidigits"),
    ("goose_opt", "nbody"),
}
SPECIFIC_BENCH = {"fasta", "knucleotide"}
LABELS = {"original": "Original", "general": "allgemein",
          "benchmark_specific": "benchmark-spezifisch", "fallback": "Fallback"}
SHORT = {"original": "O", "general": "A", "benchmark_specific": "B", "fallback": "F"}


def build_matrix():
    matrix = {}
    for b in BENCH:
        matrix[b] = {}
        for v in ORIGINALS:
            matrix[b][v] = "original"
        matrix[b]["blood_orig"] = "original"
        for v in OPT:
            if (v, b) in FALLBACK:
                matrix[b][v] = "fallback"
            elif b in SPECIFIC_BENCH:
                matrix[b][v] = "benchmark_specific"
            else:
                matrix[b][v] = "general"
    return matrix


def adoc_table(matrix):
    cols = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt", "blood_orig", "blood",
            "goose", "goose_opt", "go", "go_opt", "csharp", "csharp_opt", "python_jit", "python_opt",
            "javascript", "javascript_opt"]
    names = {"c": "C O", "c_opt": "C opt", "cpp": "C++ O", "cpp_opt": "C++ opt",
             "rust": "Rust O", "rust_opt": "Rust opt", "blood_orig": "Blood", "blood": "Blood opt",
             "goose": "Goose", "goose_opt": "Goose opt", "go": "Go O", "go_opt": "Go opt", "csharp": "C# O", "csharp_opt": "C# opt",
             "python_jit": "Py JIT", "python_opt": "Py opt", "javascript": "JS O", "javascript_opt": "JS opt"}
    lines = ["[options=\"header\",cols=\"2," + ",".join(["1"] * len(cols)) + "\"]", "|===",
             "| Benchmark | " + " | ".join(names[c] for c in cols)]
    for b in BENCH:
        lines.append(f"| {b} | " + " | ".join(SHORT[matrix[b][c]] for c in cols))
    lines.append("|===")
    lines.append("")
    lines.append("Legende: O = Original/unoptimiert, A = allgemeine Optimierung, B = benchmark-spezifisch, F = Fallback/unveränderte Quelle.")
    return "\n".join(lines) + "\n"


def main():
    matrix = build_matrix()
    (ROOT / "data" / "optimization_matrix.json").write_text(json.dumps(matrix, indent=2) + "\n")
    (ROOT / "docs" / "optimization_matrix_table.adoc").write_text(adoc_table(matrix))
    print("optimization_matrix.json und optimization_matrix_table.adoc geschrieben")


if __name__ == "__main__":
    main()

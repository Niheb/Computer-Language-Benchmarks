#!/usr/bin/env python3
import sys
import bench_common

VERSIONS = ["c", "c_opt", "rust", "rust_opt", "blood_opt", "blood", "goose", "goose_opt", "go", "go_opt", "cpp", "cpp_opt", "csharp", "csharp_opt", "python_jit", "python_opt", "javascript", "javascript_opt"]
BENCHMARKS = [
    ("binarytrees", ["21"], None, "21"),
    ("fannkuchredux", ["12"], None, "12"),
    ("fasta", ["25000000"], None, "25000000"),
    ("knucleotide", [], "bench_inputs/fasta25000000.txt", "fasta 25000000 (243 MiB)"),
    ("mandelbrot", ["16000"], None, "16000"),
    ("nbody", ["50000000"], None, "50000000"),
    ("pidigits", ["10000"], None, "10000"),
    ("regexredux", [], "bench_inputs/fasta5000000.txt", "fasta 5000000 (49 MiB)"),
    ("revcomp", [], "bench_inputs/fasta10000000.txt", "fasta 10000000 (97 MiB)"),
    ("spectralnorm", ["5500"], None, "5500"),
]

def _has_custom_output(argv):
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--variants":
            i += 2
            continue
        if not a.startswith("--"):
            return True
        i += 1
    return False


if __name__ == "__main__":
    argv = sys.argv[1:]
    variant_outputs = None
    if not _has_custom_output(argv):
        variant_outputs = {"blood": "data/blood_0030_results.json"}
    bench_common.run_suite(VERSIONS, BENCHMARKS, argv, default_out="bench_results_python_js_opt.json", variant_outputs=variant_outputs)

#!/usr/bin/env python3
"""Ein-Kommando-Pipeline: bauen -> messen -> verifizieren -> Diagramme/Website/Bericht -> Manifest."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(cmd, cwd=ROOT):
    print("$", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def build():
    scripts = ["build_c.sh", "build_c_opt.sh", "build_c_clang.sh", "build_c_clang_opt.sh",
               "build_cpp.sh", "build_cpp_opt.sh", "build_go.sh", "build_go_opt.sh", "build_goose.sh", "build_goose_opt.sh",
               "build_csharp.sh", "build_csharp_opt.sh", "build_python.sh", "build_python_opt.sh",
               "build_javascript.sh", "build_javascript_opt.sh"]
    for s in scripts:
        if (ROOT / s).exists():
            run(["sh", s])
    # Rust
    for workspace, target in (("rust_build", "rust"), ("rust_opt", "rust_opt")):
        run(["cargo", "build", "--release", "--manifest-path", str(ROOT / workspace / "Cargo.toml")])
        out = ROOT / "build" / target
        out.mkdir(parents=True, exist_ok=True)
        for b in ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
                  "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]:
            src = ROOT / workspace / "target" / "release" / b
            if src.exists():
                (out / b).write_bytes(src.read_bytes())
                (out / b).chmod(0o755)
    # Blood (falls CLI vorhanden)
    blood = ROOT / "blood"
    if (blood / "package.blood").exists():
        out = ROOT / "build" / "blood"
        out.mkdir(parents=True, exist_ok=True)
        env = dict(__import__("os").environ, BLOOD_CPU="native")
        for b in ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
                  "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]:
            r = subprocess.run(["blood", "build", f"blood_bench.{b}.main", "-o", str(out / b),
                                "--release", "--opt", "3"], cwd=blood, env=env)
            if r.returncode != 0:
                print("WARNUNG: Blood-Build fehlgeschlagen fuer", b, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--measure", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--jit", action="store_true")
    ap.add_argument("--scaling", action="store_true")
    ap.add_argument("--compiler", action="store_true")
    ap.add_argument("--goose-compiler", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--site", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--manifest", action="store_true")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    if a.all:
        a.build = a.measure = a.verify = a.jit = a.scaling = a.compiler = True
        a.goose_compiler = a.site = a.report = a.manifest = a.check = True
    if not any([a.build, a.measure, a.verify, a.jit, a.scaling, a.compiler,
                a.goose_compiler, a.site, a.report, a.manifest, a.check]):
        ap.print_help()
        return
    py = sys.executable
    if a.build:
        build()
    if a.measure:
        run([py, "run_bench_all.py", "bench_results_python_js_opt.json"])
    if a.verify:
        run([py, "verify_outputs.py", "--force"])
    if a.jit:
        run([py, "python_support/verify_jit_benchmarks.py"])
    if a.scaling:
        run([py, "run_scaling.py"])
        run([py, "plot_scaling.py"])
    if a.compiler:
        run([py, "run_compiler_comparison.py"])
        run([py, "plot_compiler.py"])
    if a.goose_compiler:
        run(["sh", "build_goose_opt_gcc.sh"])
        run([py, "run_goose_compiler_comparison.py"])
        run([py, "plot_goose.py"])
        run([py, "significance.py"])
    if a.manifest:
        run([py, "write_manifest.py"])
    if a.site:
        run([py, "build_results_site.py"])
    if a.check:
        run([py, "-m", "unittest", "discover", "-s", "tests", "-v"])
        run([py, "verify_all.py"])
    if a.report:
        run([py, "plot_boxplot.py"])
        run([py, "plot_code_lines.py"])
        if (ROOT / "scaling_results.json").exists():
            run([py, "plot_scaling.py"])
        if (ROOT / "compiler_comparison.json").exists():
            run([py, "plot_compiler.py"])
        run(["asciidoctor", "-v", "benchmark_results.adoc", "-o", "benchmark_results.html"])
        run(["asciidoctor", "-v", "BENUTZERHANDBUCH.adoc", "-o", "BENUTZERHANDBUCH.html"])
        if (ROOT / "i18n_en.json").exists():
            run([py, "i18n_site.py", "--docs"])


if __name__ == "__main__":
    main()

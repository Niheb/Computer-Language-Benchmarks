#!/usr/bin/env python3
"""Ein-Kommando-Pipeline: bauen -> messen -> verifizieren -> Diagramme/Website/Bericht -> Manifest."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cmd, cwd=ROOT):
    print("$", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def build():
    scripts = ["scripts/build/build_c.sh", "scripts/build/build_c_opt.sh", "scripts/build/build_c_clang.sh", "scripts/build/build_c_clang_opt.sh",
               "scripts/build/build_cpp.sh", "scripts/build/build_cpp_opt.sh", "scripts/build/build_go.sh", "scripts/build/build_go_opt.sh", "scripts/build/build_goose.sh", "scripts/build/build_goose_opt.sh",
               "scripts/build/build_csharp.sh", "scripts/build/build_csharp_opt.sh", "scripts/build/build_python.sh", "scripts/build/build_python_opt.sh",
               "scripts/build/build_javascript.sh", "scripts/build/build_javascript_opt.sh"]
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
        run([py, "scripts/run_bench_all.py"])
    if a.verify:
        run([py, "scripts/verify_outputs.py", "--force"])
    if a.jit:
        run([py, "python_support/verify_jit_benchmarks.py"])
    if a.scaling:
        run([py, "scripts/run_scaling.py"])
        run([py, "scripts/plot_scaling.py"])
    if a.compiler:
        run([py, "scripts/run_compiler_comparison.py"])
        run([py, "scripts/plot_compiler.py"])
    if a.goose_compiler:
        run(["sh", "scripts/build/build_goose_opt_gcc.sh"])
        run([py, "scripts/run_goose_compiler_comparison.py"])
        run([py, "scripts/plot_goose.py"])
        run([py, "scripts/significance.py"])
    if a.manifest:
        run([py, "scripts/write_manifest.py"])
    if a.site:
        run([py, "scripts/build_results_site.py"])
    if a.check:
        run([py, "-m", "unittest", "discover", "-s", "tests", "-v"])
        run([py, "scripts/verify_all.py"])
    if a.report:
        run([py, "scripts/plot_boxplot.py"])
        run([py, "scripts/plot_code_lines.py"])
        if (ROOT / "data" / "scaling_results.json").exists():
            run([py, "scripts/plot_scaling.py"])
        if (ROOT / "data" / "compiler_comparison.json").exists():
            run([py, "scripts/plot_compiler.py"])
        run(["asciidoctor", "-v", "docs/benchmark_results.adoc", "-o", "docs/benchmark_results.html"])
        run(["asciidoctor", "-v", "docs/BENUTZERHANDBUCH.adoc", "-o", "docs/BENUTZERHANDBUCH.html"])
        if (ROOT / "data" / "i18n_en.json").exists():
            run([py, "scripts/i18n_site.py", "--docs"])


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Ein-Kommando-Pipeline: bauen -> messen -> verifizieren -> Diagramme/Website/Bericht -> Manifest."""
import argparse
import os
import shutil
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
    for workspace, target in (("sources/rust", "rust"), ("sources/rust_opt", "rust_opt")):
        run(["cargo", "build", "--release", "--manifest-path", str(ROOT / workspace / "Cargo.toml")])
        out = ROOT / "build" / target
        out.mkdir(parents=True, exist_ok=True)
        for b in ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
                  "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]:
            src = ROOT / workspace / "target" / "release" / b
            if src.exists():
                (out / b).write_bytes(src.read_bytes())
                (out / b).chmod(0o755)
    # Blood: optimized version and reconstructed unoptimized reference
    env = dict(os.environ, BLOOD_CPU="native")
    env["PATH"] = os.pathsep.join([
        str(Path.home() / ".local/bin"), str(Path.home() / ".blood/bin"), env.get("PATH", "")])
    blood_exe = shutil.which("blood", path=env["PATH"])
    if not blood_exe:
        raise RuntimeError(
            "Blood compiler 'blood' not found in PATH "
            "(looked in ~/.local/bin, ~/.blood/bin and PATH)")
    for source_name, target_name in (("blood", "blood"), ("blood_orig", "blood_orig")):
        pkg = ROOT / "sources" / source_name
        if not (pkg / "package.blood").exists():
            print(f"SKIP: {source_name}/package.blood not found", flush=True)
            continue
        out = ROOT / "build" / target_name
        out.mkdir(parents=True, exist_ok=True)
        print(f"== Blood build ({target_name})", flush=True)
        for b in ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
                  "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]:
            r = subprocess.run([blood_exe, "build", f"blood_bench.{b}.main", "-o", str(out / b),
                                "--release", "--opt", "3"], cwd=pkg, env=env)
            if r.returncode != 0:
                raise RuntimeError(f"Blood build failed for {target_name}/{b} (exit code {r.returncode})")
            print(f"  built {target_name}/{b}", flush=True)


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
    ap.add_argument("--force", action="store_true", help="Benchmarks ohne Cache neu messen")
    a = ap.parse_args()
    if a.all:
        a.build = a.measure = a.verify = a.jit = a.scaling = a.compiler = True
        a.goose_compiler = a.site = a.report = a.manifest = a.check = True
        a.force = True
    if not any([a.build, a.measure, a.verify, a.jit, a.scaling, a.compiler,
                a.goose_compiler, a.site, a.report, a.manifest, a.check]):
        ap.print_help()
        return
    py = sys.executable
    if a.build:
        build()
    if a.measure:
        print("== Benchmarks (18 Varianten inkl. blood und blood_orig) werden gemessen", flush=True)
        measure_cmd = [py, "scripts/run_bench_all.py"]
        if a.force:
            measure_cmd.append("--force")
        run(measure_cmd)
    if a.verify:
        run([py, "scripts/verify_outputs.py", "--force"])
    if a.jit:
        run([py, "sources/support/python/verify_jit_benchmarks.py"])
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

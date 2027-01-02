#!/usr/bin/env python3
"""Prüft die Ausgaben aller Varianten je Benchmark byteweise per SHA-256.

Die Ausgaben werden in eine temporäre Datei geschrieben (wichtig für das
unoptimierte JavaScript-fasta, das bei Pipes nicht deterministisch ist),
gehasht und danach gelöscht. Ergebnis: output_verification.json.
"""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCHMARKS = {
    "binarytrees": (["21"], None),
    "fannkuchredux": (["12"], None),
    "fasta": (["25000000"], None),
    "knucleotide": ([], "bench_inputs/fasta25000000.txt"),
    "mandelbrot": (["16000"], None),
    "nbody": (["50000000"], None),
    "pidigits": (["10000"], None),
    "regexredux": ([], "bench_inputs/fasta5000000.txt"),
    "revcomp": ([], "bench_inputs/fasta10000000.txt"),
    "spectralnorm": (["5500"], None),
}
VARIANTS = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt",
            "go", "go_opt", "blood", "blood_orig", "goose", "goose_opt", "csharp", "csharp_opt",
            "python_jit", "python_opt", "javascript", "javascript_opt"]
SLOW_PY = {"binarytrees", "fannkuchredux", "mandelbrot", "nbody", "spectralnorm"}
ENV = dict(os.environ, LC_ALL="C", LANG="C")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


KNOWN_EXCEPTIONS = {("cpp", "mandelbrot")}


def compare_hash(benchmark, variant, digest, ref):
    """Vergleicht einen gemessenen Output-Hash mit den Referenz-Hashes."""
    if (variant, benchmark) in KNOWN_EXCEPTIONS:
        return "known_exception"
    old = ref.get(benchmark, {})
    others = {e.get("sha256") for vv, e in old.items()
              if vv != variant and e.get("status") == "ok" and e.get("sha256")}
    return (digest in others) if others else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-slow-python", action="store_true")
    ap.add_argument("--benchmarks", nargs="*")
    ap.add_argument("--variants", nargs="*")
    ap.add_argument("--out", default=str(ROOT / "data" / "output_verification.json"))
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    benchmarks = args.benchmarks or list(BENCHMARKS)
    variants = args.variants or VARIANTS
    out = {}
    if Path(args.out).exists():
        try:
            out = json.loads(Path(args.out).read_text())
        except Exception:
            out = {}
    for bench in benchmarks:
        bench_args, stdin_file = BENCHMARKS[bench]
        entries = out.setdefault(bench, {})
        for v in variants:
            if args.skip_slow_python and v in ("python_jit", "python_opt") and bench in SLOW_PY:
                continue
            if not args.force and v in entries and entries[v].get("status") == "ok":
                continue
            exe = ROOT / "build" / v / bench
            if not exe.exists():
                entries[v] = {"status": "missing"}
                continue
            with tempfile.NamedTemporaryFile(dir="/tmp", delete=False) as tf:
                tmp = Path(tf.name)
            fh = open(ROOT / stdin_file, "rb") if stdin_file else subprocess.DEVNULL
            t0 = time.perf_counter()
            try:
                proc = subprocess.run([str(exe)] + bench_args, stdin=fh,
                                      stdout=open(tmp, "wb"), stderr=subprocess.PIPE,
                                      env=ENV)
            finally:
                if stdin_file:
                    fh.close()
            dt = time.perf_counter() - t0
            if proc.returncode != 0:
                entries[v] = {"status": "failed", "returncode": proc.returncode,
                              "stderr": proc.stderr[:200].decode(errors="replace")}
            else:
                entries[v] = {"status": "ok", "sha256": sha256_file(tmp),
                              "bytes": tmp.stat().st_size, "seconds": round(dt, 4)}
            tmp.unlink(missing_ok=True)
            print(bench, v, entries[v]["status"], entries[v].get("sha256", "")[:12], flush=True)
        # summarize equality per benchmark
        hashes = {v: e["sha256"] for v, e in entries.items() if e.get("status") == "ok"}
        groups = {}
        for v, h in hashes.items():
            groups.setdefault(h, []).append(v)
        print(f"== {bench}: {len(groups)} Ausgabegruppe(n):",
              [sorted(g) for g in groups.values()], flush=True)
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print("geschrieben:", args.out)


if __name__ == "__main__":
    main()

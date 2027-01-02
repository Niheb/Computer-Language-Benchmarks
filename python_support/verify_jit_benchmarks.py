#!/usr/bin/env python3
"""Prüft je optimiertem Python-Benchmark, ob während der Ausführung eine
ausführbare anonyme JIT-Speicherseite entsteht (Prozess + Kindprozesse).
Alle Benchmarks laufen mit den vollen Benchmark-Argumenten; das Ergebnis wird in
jit_verification.json festgehalten."""
import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = {
    "binarytrees": (["21"], None, True),
    "fannkuchredux": (["12"], None, True),
    "fasta": (["25000000"], None, True),
    "knucleotide": ([], "bench_inputs/fasta25000000.txt", True),
    "mandelbrot": (["16000"], None, True),
    "nbody": (["50000000"], None, True),
    "pidigits": (["10000"], None, True),
    "regexredux": ([], "bench_inputs/fasta5000000.txt", True),
    "revcomp": ([], "bench_inputs/fasta10000000.txt", True),
    "spectralnorm": (["5500"], None, True),
}
selected = [a for a in __import__("sys").argv[1:] if not a.startswith("--")]
if selected:
    BENCH = {k: v for k, v in BENCH.items() if k in selected}
ENV = dict(os.environ, LC_ALL="C", PYTHON_JIT="1")


def children(pid):
    out = []
    try:
        tids = os.listdir(f"/proc/{pid}/task")
    except OSError:
        return out
    for tid in tids:
        try:
            data = Path(f"/proc/{pid}/task/{tid}/children").read_text().split()
        except OSError:
            continue
        out.extend(int(x) for x in data)
    return out


def tree(pid):
    seen, stack = set(), [pid]
    while stack:
        p = stack.pop()
        if p in seen or not Path(f"/proc/{p}").exists():
            continue
        seen.add(p)
        stack.extend(children(p))
    return seen


def has_anon_exec(pid):
    try:
        lines = Path(f"/proc/{pid}/maps").read_text().splitlines()
    except OSError:
        return False
    for line in lines:
        parts = line.split()
        if len(parts) >= 2 and "x" in parts[1] and len(parts) == 5:
            return True
    return False


def main():
    out_path = ROOT / "data" / "jit_verification.json"
    out = {}
    if out_path.exists():
        try:
            out = json.loads(out_path.read_text())
        except Exception:
            out = {}
    for name, (args, stdin_file, full) in BENCH.items():
        exe = ROOT / "build" / "python_opt" / name
        fh = open(ROOT / stdin_file, "rb") if stdin_file else subprocess.DEVNULL
        t0 = time.perf_counter()
        proc = subprocess.Popen([str(exe)] + args, stdin=fh,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=ENV)
        seen_jit = False
        pids = set()
        while proc.poll() is None:
            for p in tree(proc.pid):
                pids.add(p)
                if has_anon_exec(p):
                    seen_jit = True
            if time.perf_counter() - t0 > 600:
                proc.kill()
                break
            time.sleep(0.01)
        proc.wait()
        if stdin_file:
            fh.close()
        dt = time.perf_counter() - t0
        out[name] = {"args": args, "stdin": stdin_file, "full_benchmark_args": full,
                     "seconds": round(dt, 3), "returncode": proc.returncode,
                     "processes_seen": len(pids), "jit_code_page_seen": seen_jit}
        print(name, out[name], flush=True)
    out_path.write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Misst den Gesamtspeicher eines Prozessbaums (Summe PSS/RSS) während eines Laufs."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = [
    ("python_jit", "binarytrees", ["21"], None),
    ("python_jit", "fannkuchredux", ["12"], None),
    ("python_jit", "fasta", ["25000000"], None),
    ("python_jit", "knucleotide", [], "bench_inputs/fasta25000000.txt"),
    ("python_jit", "mandelbrot", ["16000"], None),
    ("python_jit", "regexredux", [], "bench_inputs/fasta5000000.txt"),
    ("python_jit", "revcomp", [], "bench_inputs/fasta10000000.txt"),
    ("python_jit", "spectralnorm", ["5500"], None),
    ("python_opt", "binarytrees", ["21"], None),
    ("python_opt", "fannkuchredux", ["12"], None),
    ("python_opt", "knucleotide", [], "bench_inputs/fasta25000000.txt"),
    ("python_opt", "mandelbrot", ["16000"], None),
    ("python_opt", "regexredux", [], "bench_inputs/fasta5000000.txt"),
    ("python_opt", "revcomp", [], "bench_inputs/fasta10000000.txt"),
    ("python_opt", "spectralnorm", ["5500"], None),
]
ENV = dict(os.environ, LC_ALL="C", LANG="C")


def children(pid):
    out = []
    try:
        tids = os.listdir(f"/proc/{pid}/task")
    except OSError:
        return out
    for tid in tids:
        try:
            out.extend(int(x) for x in Path(f"/proc/{pid}/task/{tid}/children").read_text().split())
        except OSError:
            pass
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
        for line in Path(f"/proc/{pid}/maps").read_text().splitlines():
            parts = line.split()
            if len(parts) >= 2 and "x" in parts[1] and len(parts) == 5:
                return True
    except OSError:
        pass
    return False


def mem_kb(pid):
    pss = rss = 0
    try:
        for line in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
            if line.startswith("Pss:"):
                pss = int(line.split()[1])
            elif line.startswith("Rss:"):
                rss = int(line.split()[1])
    except OSError:
        pass
    return pss, rss


def measure(variant, name, args, stdin_file):
    exe = ROOT / "build" / variant / name
    fh = open(ROOT / stdin_file, "rb") if stdin_file else subprocess.DEVNULL
    t0 = time.perf_counter()
    proc = subprocess.Popen([str(exe)] + args, stdin=fh,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=ENV)
    peak_pss = peak_rss = 0
    max_procs = 0
    jit_seen = False
    checked = set()
    poll = 0
    while proc.poll() is None:
        pids = tree(proc.pid)
        if len(pids) > max_procs:
            max_procs = len(pids)
        spss = srss = 0
        for p in pids:
            pss, rss = mem_kb(p)
            spss += pss
            srss += rss
            if p not in checked and poll % 5 == 0:
                checked.add(p)
                if has_anon_exec(p):
                    jit_seen = True
        if spss > peak_pss:
            peak_pss = spss
        if srss > peak_rss:
            peak_rss = srss
        poll += 1
        time.sleep(0.05)
    proc.wait()
    if stdin_file:
        fh.close()
    return {"variant": variant, "benchmark": name, "seconds": round(time.perf_counter() - t0, 3),
            "returncode": proc.returncode, "peak_pss_kb": peak_pss, "peak_rss_sum_kb": peak_rss,
            "max_processes": max_procs, "jit_code_page_seen": jit_seen}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    runs = 5
    if "--runs" in sys.argv:
        runs = int(sys.argv[sys.argv.index("--runs") + 1])
        args = [a for a in args if a != str(runs)]
    def measure_many(spec):
        per = [measure(*spec) for _ in range(runs)]
        first = dict(per[0])
        pss = [x["peak_pss_kb"] for x in per]
        first["runs"] = runs
        first["runs_pss_kb"] = pss
        first["peak_pss_kb"] = sum(pss) / len(pss)
        first["peak_rss_sum_kb"] = max(x["peak_rss_sum_kb"] for x in per)
        first["seconds"] = round(sum(x["seconds"] for x in per), 3)
        first["runs_jit_code_page_seen"] = [x["jit_code_page_seen"] for x in per]
        first["jit_code_page_seen"] = any(x["jit_code_page_seen"] for x in per)
        return first
    if len(args) >= 2:
        variant, name = args[0], args[1]
        spec = next(t for t in TESTS if t[0] == variant and t[1] == name)
        print(json.dumps(measure_many(spec)))
        return
    out = []
    for spec in TESTS:
        r = measure_many(spec)
        out.append(r)
        print(json.dumps(r), flush=True)
        Path(ROOT / "rss_tree_verification.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()

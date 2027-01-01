#!/usr/bin/env python3
"""Misst Binary-Groesse, externe Shared Libraries und Kaltstart-Latenz (pidigits 1)."""
import json, re, statistics, subprocess
from pathlib import Path
import bench_common

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "binary_metrics.json"
BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
VERSIONS = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt",
            "blood_orig", "blood", "goose", "goose_opt", "go", "go_opt",
            "csharp", "csharp_opt", "python_jit", "python_opt",
            "javascript", "javascript_opt"]
RUNTIMES = {"python_jit", "python_opt", "javascript", "javascript_opt"}
CORE_LIBS = {"linux-vdso.so.1", "libc.so.6", "libm.so.6", "libpthread.so.0", "librt.so.1",
             "libdl.so.2", "ld-linux-x86-64.so.2", "libgcc_s.so.1"}

def ldd_libs(binary):
    try:
        r = subprocess.run(["ldd", str(binary)], capture_output=True, text=True, timeout=10)
    except Exception:
        return []
    libs = set()
    for line in r.stdout.splitlines():
        line = line.strip()
        if "=>" in line:
            name = line.split("=>")[0].strip()
        elif line.startswith("/"):
            name = Path(line.split(" (")[0]).name
        else:
            continue
        base = Path(name).name
        if base and base not in CORE_LIBS:
            libs.add(base)
    return sorted(libs)

def main():
    meta = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())["meta"]
    out = {"note": "Kaltstart: 3 Läufe von pidigits 1 mit bench_runner, Median in ms; Binary-Größe: Summe der 10 Programme in build/<variante> (nur kompilierte Varianten); Shared Libraries: Union aus ldd, ohne glibc-Kern (libc/libm/pthread/ld-linux).",
           "variants": {}}
    for v in VERSIONS:
        compiled = v not in RUNTIMES
        entry = {"compiled": compiled}
        if compiled:
            sizes = []
            libs = set()
            for b in BENCH:
                f = ROOT / "build" / v / b
                if f.exists():
                    sizes.append(f.stat().st_size)
                    libs.update(ldd_libs(f))
            entry.update({"size_bytes": sum(sizes), "size_mib": sum(sizes) / (1024 * 1024),
                          "binaries": len(sizes), "external_libs": sorted(libs)})
        else:
            sizes = []
            for b in BENCH:
                f = ROOT / "build" / v / b
                if f.exists():
                    sizes.append(f.stat().st_size)
            entry.update({"size_bytes": sum(sizes), "size_mib": sum(sizes) / (1024 * 1024),
                          "binaries": len(sizes), "external_libs": "Runtime-Wrapper"})
        # Kaltstart an pidigits 1 (sofortige Ausgabe, minimaler Rechenanteil)
        runs = []
        for _ in range(3):
            try:
                m = bench_common.run_once_metrics(v, "pidigits", ["1"], None)
                runs.append(m["seconds"] * 1000.0)
            except Exception as exc:
                runs.append(None)
        valid = [x for x in runs if x is not None]
        entry["startup_runs_ms"] = runs
        entry["startup_median_ms"] = statistics.median(valid) if valid else None
        out["variants"][v] = entry
        print(f"{v:14s} size={entry['size_mib']:.3f} MiB libs={len(entry['external_libs']) if isinstance(entry['external_libs'], list) else 'n/a'} startup={entry['startup_median_ms']} ms", flush=True)
        OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("geschrieben:", OUT)

if __name__ == "__main__":
    main()
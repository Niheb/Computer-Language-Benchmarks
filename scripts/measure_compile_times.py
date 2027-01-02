#!/usr/bin/env python3
"""Misst die Compilezeiten der kompilierten Benchmark-Varianten (alle 10 Programme je Variante).

Gemessen wird die Wall-Clock-Zeit der vorhandenen Build-Skripte bzw. Build-Befehle ab
bereinigtem Ausgabeverzeichnis und ohne vorgewaermte Build-Caches der jeweiligen Sprache:
- C/C++/Goose: frisches Ausgabeverzeichnis
- Go: zusaetzlich frischer GOCACHE (stdlib wird mitgebaut)
- Rust: frisches CARGO_TARGET_DIR (Abhaengigkeiten + Programme)
- C#: frische Projekt-/Ausgabeverzeichnisse, Build-Server vorher beendet
- Blood: BLOOD_OBJ_CACHE=0 (kein Objekt-Cache), frisches Ausgabeverzeichnis

Die Ergebnisse landen in compile_times.json.
"""
import argparse
import datetime
import json
import math
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
OUT = ROOT / "data" / "compile_times.json"
BENCHES = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
           "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
TMPBASE = Path("/tmp/opencode") if Path("/tmp/opencode").is_dir() else None


def base_env():
    env = os.environ.copy()
    if not env.get("RUSTFLAGS"):
        env["RUSTFLAGS"] = "-C target-cpu=native"
    env["PATH"] = os.path.expanduser("~/.blood/bin") + os.pathsep + env.get("PATH", "")
    if Path("/usr/share/dotnet/dotnet").exists():
        env["DOTNET_ROOT"] = "/usr/share/dotnet"
        env["PATH"] = "/usr/share/dotnet" + os.pathsep + env["PATH"]
    env.setdefault("DOTNET_CLI_TELEMETRY_OPTOUT", "1")
    env.setdefault("DOTNET_NOLOGO", "1")
    return env


def rm_tree(p):
    shutil.rmtree(p, ignore_errors=True)


def mkdtemp(prefix):
    return Path(tempfile.mkdtemp(prefix=prefix, dir=str(TMPBASE) if TMPBASE else None))


def run(cmd, cwd=None, env=None):
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        tail = "\n".join((r.stderr or "").splitlines()[-20:])
        raise RuntimeError(f"Befehl fehlgeschlagen ({r.returncode}): {' '.join(cmd)}\n{tail}")


def clean_variant(v):
    kind = v["kind"]
    targets = {
        "c": ["c"], "c_opt": ["c_opt"],
        "cpp": ["cpp"], "cpp_opt": ["cpp_opt"],
        "go": ["go"], "go_opt": ["go_opt"],
        "csharp": ["csharp", "csharp_proj"], "csharp_opt": ["csharp_opt", "csharp_opt_proj"],
        "goose": ["goose"], "goose_opt": ["goose_opt"],
        "blood": ["blood"], "blood_orig": ["blood_orig"],
        "rust": ["rust"], "rust_opt": ["rust_opt"],
    }
    for name in targets[kind]:
        rm_tree(BUILD / name)


def measure_once(v):
    kind = v["kind"]
    env = base_env()
    extra_cleanup = []
    start = None
    try:
        clean_variant(v)
        if kind in ("c", "c_opt", "cpp", "cpp_opt", "goose", "goose_opt"):
            cmd = ["sh", v["script"]]
            start = time.perf_counter()
            run(cmd, cwd=ROOT, env=env)
            elapsed = time.perf_counter() - start
        elif kind in ("go", "go_opt"):
            cache = mkdtemp(f"lang_bench_gocache_{kind}_")
            extra_cleanup.append(cache)
            env["GOCACHE"] = str(cache)
            start = time.perf_counter()
            run(["sh", v["script"]], cwd=ROOT, env=env)
            elapsed = time.perf_counter() - start
        elif kind in ("csharp", "csharp_opt"):
            # Build-Server beenden, damit jeder Lauf mit kaltem Compiler-Prozess startet.
            subprocess.run(["/usr/bin/dotnet" if Path("/usr/bin/dotnet").exists() else "dotnet", "build-server", "shutdown"], cwd=str(ROOT),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            start = time.perf_counter()
            run(["sh", v["script"]], cwd=ROOT, env=env)
            elapsed = time.perf_counter() - start
        elif kind in ("rust", "rust_opt"):
            target = mkdtemp(f"lang_bench_cargo_target_{kind}_")
            extra_cleanup.append(target)
            env["CARGO_TARGET_DIR"] = str(target)
            manifest = ROOT / v["workspace"] / "Cargo.toml"
            start = time.perf_counter()
            run(["cargo", "build", "--release", "--manifest-path", str(manifest)], cwd=ROOT, env=env)
            elapsed = time.perf_counter() - start
            out = BUILD / kind
            out.mkdir(parents=True, exist_ok=True)
            for b in BENCHES:
                src = target / "release" / b
                if not src.exists():
                    raise RuntimeError(f"Rust-Binary fehlt: {src}")
                dst = out / b
                shutil.copy2(src, dst)
                dst.chmod(0o755)
        elif kind in ("blood", "blood_orig"):
            env["BLOOD_CPU"] = "native"
            env["BLOOD_OBJ_CACHE"] = "0"
            outdir = BUILD / kind
            outdir.mkdir(parents=True, exist_ok=True)
            pkg = "blood" if kind == "blood" else "blood_orig"
            start = time.perf_counter()
            for b in BENCHES:
                run(["blood", "build", f"blood_bench.{b}.main", "-o", str(outdir / b),
                     "--release", "--opt", "3"], cwd=ROOT / "sources" / pkg, env=env)
            elapsed = time.perf_counter() - start
        else:
            raise ValueError(kind)
        # Pruefen, dass alle 10 Programme gebaut wurden
        missing = [b for b in BENCHES if not (BUILD / kind / b).exists()]
        if missing:
            raise RuntimeError(f"fehlende Binaries fuer {kind}: {missing}")
        return elapsed
    finally:
        for p in extra_cleanup:
            rm_tree(p)


def tool_version(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=15).stdout.strip().splitlines()[0]
    except Exception:
        return None


VARIANTS = [
    dict(kind="c", language="C", variant="Original", script="build_c.sh",
         command="sh build_c.sh", tool="gcc"),
    dict(kind="c_opt", language="C", variant="Optimiert", script="build_c_opt.sh",
         command="sh build_c_opt.sh", tool="gcc"),
    dict(kind="cpp", language="C++", variant="Original", script="build_cpp.sh",
         command="sh build_cpp.sh", tool="g++"),
    dict(kind="cpp_opt", language="C++", variant="Optimiert", script="build_cpp_opt.sh",
         command="sh build_cpp_opt.sh", tool="g++"),
    dict(kind="rust", language="Rust", variant="Original", workspace="sources/rust",
         command="cargo build --release --manifest-path sources/rust/Cargo.toml (frisches CARGO_TARGET_DIR, RUSTFLAGS=-C target-cpu=native)", tool="rustc/cargo"),
    dict(kind="rust_opt", language="Rust", variant="Optimiert", workspace="sources/rust_opt",
         command="cargo build --release --manifest-path sources/rust_opt/Cargo.toml (frisches CARGO_TARGET_DIR, RUSTFLAGS=-C target-cpu=native)", tool="rustc/cargo"),
    dict(kind="go", language="Go", variant="Original", script="build_go.sh",
         command="sh build_go.sh (frischer GOCACHE)", tool="go"),
    dict(kind="go_opt", language="Go", variant="Optimiert", script="build_go_opt.sh",
         command="sh build_go_opt.sh (frischer GOCACHE)", tool="go"),
    dict(kind="csharp", language="C#", variant="Original", script="build_csharp.sh",
         command="sh build_csharp.sh", tool="dotnet"),
    dict(kind="csharp_opt", language="C#", variant="Optimiert", script="build_csharp_opt.sh",
         command="sh build_csharp_opt.sh", tool="dotnet"),
    dict(kind="blood_orig", language="Blood", variant="Original",
         command="blood build blood_bench.<bench>.main --release --opt 3 (BLOOD_OBJ_CACHE=0)", tool="blood"),
    dict(kind="blood", language="Blood", variant="Optimiert",
         command="blood build blood_bench.<bench>.main --release --opt 3 (BLOOD_OBJ_CACHE=0)", tool="blood"),
    dict(kind="goose", language="Goose", variant="Original", script="build_goose.sh",
         command="sh build_goose.sh", tool="goose"),
    dict(kind="goose_opt", language="Goose", variant="Optimiert", script="build_goose_opt.sh",
         command="sh build_goose_opt.sh", tool="goose"),
]


def summarise(times):
    return {
        "runs": len(times),
        "times": [round(t, 4) for t in times],
        "median": round(statistics.median(times), 4),
        "mean": round(statistics.mean(times), 4),
        "min": round(min(times), 4),
        "max": round(max(times), 4),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=2, help="Messlaeufe je Variante (Median wird verwendet)")
    ap.add_argument("--variants", default="", help="kommagetrennte Varianten (leer = alle)")
    args = ap.parse_args()
    wanted = [v.strip() for v in args.variants.split(",") if v.strip()]
    variants = [v for v in VARIANTS if not wanted or v["kind"] in wanted]

    data = {}
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text())
            data = old.get("variants", {})
        except Exception:
            data = {}

    for v in variants:
        times = []
        for r in range(args.runs):
            t0 = time.perf_counter()
            elapsed = measure_once(v)
            times.append(elapsed)
            print(f"{v['kind']:11s} Lauf {r+1}/{args.runs}: {elapsed:8.2f} s", flush=True)
        entry = {
            "language": v["language"],
            "variant": v["variant"],
            "command": v["command"],
            "tool": v["tool"],
            **summarise(times),
        }
        data[v["kind"]] = entry
        payload = {
            "measured_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "method": "Wall-Clock-Zeit fuer alle 10 Benchmark-Programme je Variante, sauberer Build ohne vorgewaermten Build-Cache; Median aus 2-3 Messlaeufen.",
            "unit": "s",
            "variants": data,
        }
        OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print("geschrieben:", OUT)
    print(json.dumps({k: {"median": v["median"], "times": v["times"]} for k, v in sorted(data.items())}, indent=2))


if __name__ == "__main__":
    main()

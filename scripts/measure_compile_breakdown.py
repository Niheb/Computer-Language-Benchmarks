#!/usr/bin/env python3
"""Misst Compilezeiten je Programm (optimierte Fassungen) und inkrementelle Rebuild-Zeit.

- C, C++, Go, C#, Blood, Goose: einzelne Build-Aufrufe je Benchmark (sauberes Ausgabeverzeichnis,
  Thread-/Build-Server-Hinweise wie in den Build-Skripten).
- Rust: cargo build --release --timings mit frischem CARGO_TARGET_DIR; Dauer je Crate aus dem
  Cargo-Timing-Bericht.
- Inkrementeller Rebuild: binarytrees-Quelle per mtime "berühren" und einzeln neu bauen.

Ausgabe: compile_breakdown.json
"""
import json, os, re, shutil, statistics, subprocess, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
OUT = ROOT / "data" / "compile_breakdown.json"
BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]


def run(cmd, cwd=None, env=None, timeout=600):
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"FAIL {cmd}: {r.stderr[-500:]}")


def timed(cmd, cwd=None, env=None):
    t0 = time.perf_counter()
    run(cmd, cwd=cwd, env=env)
    return time.perf_counter() - t0


def base_env():
    env = os.environ.copy()
    if not env.get("RUSTFLAGS"):
        env["RUSTFLAGS"] = "-C target-cpu=native"
    env["PATH"] = os.path.expanduser("~/.blood/bin") + os.pathsep + env.get("PATH", "")
    env.setdefault("DOTNET_CLI_TELEMETRY_OPTOUT", "1")
    env.setdefault("DOTNET_NOLOGO", "1")
    return env


C_OPT_ARGS = {
    "binarytrees": ["-fopenmp"], "fannkuchredux": ["-pthread"], "fasta": [],
    "knucleotide": ["-fopenmp"], "mandelbrot": ["-mno-fma", "-fno-finite-math-only", "-fopenmp"],
    "nbody": ["-lm"], "pidigits": ["-lgmp"], "regexredux": ["-fopenmp", "-lpcre2-8"],
    "revcomp": ["-pthread"], "spectralnorm": ["-fopenmp", "-lm"],
}
CPP_OPT_ARGS = {
    "binarytrees": ["-fopenmp"], "fannkuchredux": ["-pthread"], "fasta": [],
    "knucleotide": ["-fopenmp"], "mandelbrot": ["-mno-fma", "-fno-finite-math-only", "-fopenmp"],
    "pidigits": ["-lgmp"], "regexredux": ["-fopenmp", "-lpcre2-8"], "revcomp": ["-pthread"],
    "spectralnorm": ["-fopenmp"],
}
CSHARP_CSPROJ = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <AllowUnsafeBlocks>true</AllowUnsafeBlocks>
    <ServerGarbageCollection>false</ServerGarbageCollection>
    <ConcurrentGarbageCollection>false</ConcurrentGarbageCollection>
    <PublishAot>true</PublishAot>
    <OptimizationPreference>Speed</OptimizationPreference>
    <IlcInstructionSet>native</IlcInstructionSet>
    <InvariantGlobalization>true</InvariantGlobalization>
  </PropertyGroup>
</Project>
"""


def touch_and_restore(path):
    st = path.stat()
    os.utime(path, None)
    return (st.st_atime_ns, st.st_mtime_ns)


def restore_mtime(path, saved):
    os.utime(path, ns=saved)


def c_build_env():
    return base_env()


def build_c(bench, incremental=False):
    env = base_env()
    out = BUILD / "c_opt"
    if not incremental:
        out.mkdir(parents=True, exist_ok=True)
    cmd = ["gcc", "-pipe", "-Wall", "-O3", "-fomit-frame-pointer", "-march=native", "-flto",
           f"sources/c_opt/{bench}.c", "-o", str(out / bench)] + C_OPT_ARGS[bench]
    return timed(cmd, cwd=ROOT, env=env)


def build_cpp(bench, incremental=False):
    env = base_env()
    out = BUILD / "cpp_opt"
    if not incremental:
        out.mkdir(parents=True, exist_ok=True)
    if bench == "nbody":
        cmd = ["g++", "-pipe", "-O3", "-fomit-frame-pointer", "-march=native", "-flto", "-std=c++17",
               "-Wno-ignored-attributes", "sources/cpp/nbody.cpp", "-o", str(out / bench)]
    else:
        cmd = ["g++", "-pipe", "-O3", "-fomit-frame-pointer", "-march=native", "-flto", "-std=c++20",
               f"sources/cpp_opt/{bench}.cpp", "-o", str(out / bench)] + CPP_OPT_ARGS[bench]
    return timed(cmd, cwd=ROOT, env=env)


def build_go(bench, incremental=False, gocache=None):
    env = base_env()
    env.update({"GOAMD64": "v3", "GOTOOLCHAIN": "local", "CGO_ENABLED": "1", "GOEXPERIMENT": "simd"})
    if gocache:
        env["GOCACHE"] = str(gocache)
    out = BUILD / "go_opt"
    if not incremental:
        out.mkdir(parents=True, exist_ok=True)
    if bench == "pidigits":
        return timed(["go", "build", "-o", str(out / bench), "sources/go/pidigits.go"], cwd=ROOT, env=env)
    return timed(["go", "build", "-o", f"../../build/go_opt/{bench}", f"{bench}.go"], cwd=ROOT / "sources" / "go_opt", env=env)


def build_blood(bench, incremental=False):
    env = base_env()
    env["BLOOD_CPU"] = "native"
    if not incremental:
        env["BLOOD_OBJ_CACHE"] = "0"
    out = BUILD / "blood_opt"
    if not incremental:
        out.mkdir(parents=True, exist_ok=True)
    return timed(["blood", "build", f"blood_bench.{bench}.main", "-o", str(out / bench),
                  "--release", "--opt", "3"], cwd=ROOT / "sources" / "blood_opt", env=env)


def build_goose(bench, incremental=False):
    env = base_env()
    out = BUILD / "goose_opt"
    if not incremental:
        out.mkdir(parents=True, exist_ok=True)
    cc = ROOT / "sources" / "goose_opt" / "goose_cc.sh"
    return timed(["goose", "build", f"sources/goose_opt/{bench}.goose", "-o", str(out / bench), "--cc", str(cc)], cwd=ROOT, env=env)


def build_csharp(bench, incremental=False):
    env = base_env()
    root = BUILD / "csharp_opt"
    proj_root = BUILD / "csharp_opt_proj"
    if not incremental:
        root.mkdir(parents=True, exist_ok=True)
        proj_root.mkdir(parents=True, exist_ok=True)
        subprocess.run(["/usr/bin/dotnet", "build-server", "shutdown"], cwd=str(ROOT),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = proj_root / bench
    if not incremental or not d.exists():
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "sources" / "csharp_opt" / f"{bench}.cs", d / "Program.cs")
        (d / "program.csproj").write_text(CSHARP_CSPROJ, encoding="utf-8")
    sec = timed(["/usr/bin/dotnet", "publish", "-r", "linux-x64", "-c", "Release", "-o", "out"], cwd=d, env=env)
    if not incremental:
        shutil.copy2(d / "out" / "program", root / bench)
        os.chmod(root / bench, 0o755)
    return sec


def build_rust(incremental=False):
    env = base_env()
    manifest = ROOT / "sources" / "rust_opt" / "Cargo.toml"
    if not incremental:
        target = Path(tempfile.mkdtemp(prefix="lang_bench_br_", dir="/tmp/opencode"))
        env["CARGO_TARGET_DIR"] = str(target)
        t0 = time.perf_counter()
        run(["cargo", "build", "--release", "--timings", "--manifest-path", str(manifest)], cwd=ROOT, env=env)
        total = time.perf_counter() - t0
        # Timing-HTML parsen
        htmls = sorted((target / "cargo-timings").glob("cargo-timing-*.html"))
        units = {}
        if htmls:
            text = htmls[-1].read_text(encoding="utf-8", errors="replace")
            m = re.search(r"const UNIT_DATA = (\[.*?\]);", text, re.S)
            if m:
                data = json.loads(m.group(1))
                for u in data:
                    name = u.get("name")
                    if name in BENCH and u.get("duration") is not None:
                        units[name] = max(units.get(name, 0.0), float(u["duration"]))
        # Binaries in build/rust_opt kopieren
        out = BUILD / "rust_opt"
        out.mkdir(parents=True, exist_ok=True)
        for b in BENCH:
            src = target / "release" / b
            if src.exists():
                shutil.copy2(src, out / b)
                os.chmod(out / b, 0o755)
        shutil.rmtree(target, ignore_errors=True)
        return units, total
    # inkrementeller Rebuild von binarytrees im Standard-Target
    env.pop("CARGO_TARGET_DIR", None)
    shutil.rmtree(ROOT / "sources" / "rust_opt" / "target" / "release" / ".fingerprint" / "binarytrees-dummy", ignore_errors=True)
    return timed(["cargo", "build", "--release", "-p", "binarytrees", "--manifest-path", str(manifest)], cwd=ROOT, env=env), None


def main():
    out = {"note": "Compilezeiten je Programm (optimierte Fassungen; sauberer Build) und inkrementelle Rebuild-Zeit für binarytrees (Quelle per mtime berührt).",
           "variants": ["c_opt", "cpp_opt", "rust_opt", "go_opt", "csharp_opt", "blood_opt", "goose_opt"],
           "per_program_s": {}, "incremental_s": {}}
    names = {"c_opt": "C optimiert", "cpp_opt": "C++ optimiert", "rust_opt": "Rust optimiert",
             "go_opt": "Go optimiert", "csharp_opt": "C# optimiert", "blood_opt": "Blood optimiert",
             "goose_opt": "Goose optimiert"}
    out["labels"] = names
    # saubere Ausgabeverzeichnisse
    for d in ("c_opt", "cpp_opt", "go_opt", "csharp_opt", "csharp_opt_proj", "blood_opt", "goose_opt"):
        shutil.rmtree(BUILD / d, ignore_errors=True)
    gocache = Path(tempfile.mkdtemp(prefix="lang_bench_br_go_", dir="/tmp/opencode"))
    per = {b: {} for b in BENCH}
    # C, C++, Go, Blood, Goose: je Programm
    for v, fn in (("c_opt", build_c), ("cpp_opt", build_cpp), ("go_opt", build_go),
                  ("blood_opt", build_blood), ("goose_opt", build_goose), ("csharp_opt", build_csharp)):
        for b in BENCH:
            sec = fn(b) if v != "go_opt" else build_go(b, False, gocache)
            per[b][v] = sec
            print(f"{v:10s} {b:14s} {sec:7.3f}s", flush=True)
    # Rust
    rust_units, rust_total = build_rust(False)
    print("rust_opt gesamt:", round(rust_total, 3), "units:", {k: round(x, 2) for k, x in rust_units.items()}, flush=True)
    for b in BENCH:
        per[b]["rust_opt"] = rust_units.get(b)
    # Inkrementell: binarytrees
    for v, fn, src in (
        ("c_opt", build_c, ROOT / "sources" / "c_opt" / "binarytrees.c"),
        ("cpp_opt", build_cpp, ROOT / "sources" / "cpp_opt" / "binarytrees.cpp"),
        ("go_opt", lambda b, incremental=False: build_go(b, incremental, gocache), ROOT / "sources" / "go_opt" / "binarytrees.go"),
        ("csharp_opt", build_csharp, BUILD / "csharp_opt_proj" / "binarytrees" / "Program.cs"),
        ("blood_opt", build_blood, ROOT / "sources" / "blood_opt" / "binarytrees.blood"),
        ("goose_opt", build_goose, ROOT / "sources" / "goose_opt" / "binarytrees.goose"),
    ):
        saved = touch_and_restore(src)
        try:
            inc = fn("binarytrees", incremental=True)
        finally:
            restore_mtime(src, saved)
        out["incremental_s"][v] = {"clean_binarytrees_s": per["binarytrees"].get(v), "incremental_s": inc}
        print(f"inkrementell {v:10s} binarytrees {inc:7.3f}s", flush=True)
    # Rust inkrementell (binarytrees)
    src = ROOT / "sources" / "rust_opt" / "binarytrees" / "binarytrees.rs"
    saved = touch_and_restore(src)
    try:
        inc, _ = build_rust(True)
    finally:
        restore_mtime(src, saved)
    out["incremental_s"]["rust_opt"] = {"clean_binarytrees_s": per["binarytrees"].get("rust_opt"), "incremental_s": inc}
    out["per_program_s"] = per
    OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    shutil.rmtree(gocache, ignore_errors=True)
    print("geschrieben:", OUT)

if __name__ == "__main__":
    main()
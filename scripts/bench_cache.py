#!/usr/bin/env python3
"""Inkrementelle Messsteuerung fuer die Benchmark-Skripte.

Ein Test (Variante x Benchmark) wird nur dann neu gemessen, wenn sich sein
Fingerabdruck aendert. Der Fingerabdruck umfasst:
  * den Inhalt der Quell-/Konfigurationsdateien der Variante fuer diesen Benchmark
    (inklusive Build-Skript, Abhaengigkeitslisten bzw. Lockdateien),
  * die Version des Compilers bzw. Interpreters,
  * die Versionen der vom Benchmark/der Variante verwendeten Systembibliotheken.
Unveraenderte Tests werden mit ihren bisherigen Messwerten aus den vorhandenen
bench_results_*.json uebernommen (Schluessel: Variante, Benchmark, Fingerabdruck).
"""
import functools
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON_JIT = os.environ.get("PYTHON_JIT", str(Path.home() / ".local/bin/python3.14"))


def _files_for(variant, bench):
    if variant == "c":
        pats = [f"sources/c/{bench}.c", "sources/c/include/*", "scripts/build/build_c.sh"]
        return pats
    if variant == "c_opt":
        return [f"sources/c_opt/{bench}.c", "scripts/build/build_c_opt.sh"]
    if variant == "cpp":
        return [f"sources/cpp/{bench}.cpp", "scripts/build/build_cpp.sh"]
    if variant == "cpp_opt":
        return [f"sources/cpp_opt/{bench}.cpp", f"sources/cpp/{bench}.cpp", "scripts/build/build_cpp_opt.sh"]
    if variant == "rust":
        return [f"sources/rust/{bench}/{bench}.rs", f"sources/rust/{bench}/Cargo.toml",
                "sources/rust/Cargo.toml", "sources/rust/Cargo.lock"]
    if variant == "rust_opt":
        return [f"sources/rust_opt/{bench}/{bench}.rs", f"sources/rust_opt/{bench}/Cargo.toml",
                "sources/rust_opt/Cargo.toml", "sources/rust_opt/Cargo.lock"]
    if variant == "blood":
        return [f"sources/blood/{bench}.blood", "sources/blood/common.blood",
                "sources/blood/package.blood", "sources/blood/package.lock"]
    if variant == "blood_orig":
        return [f"sources/blood_orig/{bench}.blood", "sources/blood_orig/common.blood",
                "sources/blood_orig/package.blood", "sources/blood_orig/package.lock"]
    if variant == "goose":
        return [f"sources/goose/{bench}.goose", "scripts/build/build_goose.sh"]
    if variant == "goose_opt":
        pats = [f"sources/goose_opt/{bench}.goose", "sources/goose_opt/goose_cc.sh",
                "scripts/build/build_goose_opt.sh"]
        if bench == "pidigits":
            pats += ["sources/goose_opt/pidigits.build", "sources/goose_opt/pidigits_empty.c",
                     "sources/goose_opt/pidigits_gmp.h"]
        else:
            pats += [f"sources/goose_opt/{bench}.build", f"sources/goose_opt/{bench}_*.c",
                     f"sources/goose_opt/{bench}_*.h"]
        return pats
    if variant == "go":
        return [f"sources/go/{bench}.go", "sources/go/go.mod", "sources/go/go.sum",
                "scripts/build/build_go.sh"]
    if variant == "go_opt":
        return [f"sources/go_opt/{bench}.go", "sources/go_opt/go.mod", "sources/go_opt/go.sum",
                f"sources/go/{bench}.go", "scripts/build/build_go_opt.sh"]
    if variant == "csharp":
        pats = [f"sources/csharp/{bench}.cs", "scripts/build/build_csharp.sh"]
        if bench == "knucleotide":
            pats.append("sources/support/csharp/*.cs")
        return pats
    if variant == "csharp_opt":
        return [f"sources/csharp_opt/{bench}.cs", "scripts/build/build_csharp_opt.sh"]
    if variant == "python_jit":
        return [f"sources/python/{bench}.py", "sources/support/python/run_fork.py",
                "scripts/build/build_python.sh"]
    if variant == "python_opt":
        return [f"sources/python_opt/{bench}.py", "sources/support/python/run_fork.py",
                "scripts/build/build_python_opt.sh"]
    if variant == "javascript":
        pats = [f"sources/javascript/{bench}.js", "scripts/build/build_javascript.sh"]
        if bench == "pidigits":
            pats += ["sources/javascript/package.json", "sources/javascript/package-lock.json"]
        return pats
    if variant == "javascript_opt":
        pats = [f"sources/javascript_opt/{bench}.js", "scripts/build/build_javascript_opt.sh"]
        if bench == "pidigits":
            pats += ["sources/javascript/package.json", "sources/javascript/package-lock.json"]
        return pats
    raise KeyError(f"unbekannte Variante: {variant}")


def source_files(variant, bench, root=ROOT):
    root = Path(root)
    out = []
    for pat in _files_for(variant, bench):
        out.extend(p for p in root.glob(pat) if p.is_file())
    return sorted(set(out))


def _run(cmd, env=None, timeout=20):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
        return (r.stdout or r.stderr or "").strip()
    except Exception as e:
        return f"missing: {e}"


@functools.lru_cache(maxsize=None)
def _tool_version_cached(variant):
    if variant in ("c", "c_opt"):
        return _run(["gcc", "--version"]).splitlines()[0]
    if variant in ("cpp", "cpp_opt"):
        return _run(["g++", "--version"]).splitlines()[0]
    if variant in ("rust", "rust_opt"):
        return _run(["rustc", "--version"]) + " | " + _run(["cargo", "--version"])
    if variant in ("blood", "blood_orig"):
        return _run(["blood", "--version"]).splitlines()[0]
    if variant in ("go", "go_opt"):
        return _run(["go", "version"])
    if variant in ("csharp", "csharp_opt"):
        return "dotnet " + _run(["/usr/bin/dotnet" if Path("/usr/bin/dotnet").exists() else "dotnet", "--version"])
    if variant in ("python_jit", "python_opt"):
        py = PYTHON_JIT if Path(PYTHON_JIT).exists() else "python3.14"
        out = _run([py, "-c",
                    "import sys; print(sys.version.replace(chr(10), ' ')); "
                    "print('jit_available=' + str(getattr(sys, '_jit', None) and sys._jit.is_available()))"])
        return Path(py).resolve().name + " " + out.replace("\n", " | ")
    if variant == "goose":
        return _run(["goose", "--version"])
    if variant == "goose_opt":
        return _run(["goose", "--version"]) + " | " + _run(["clang", "--version"]).splitlines()[0] + " -O3 -march=native"
    if variant in ("javascript", "javascript_opt"):
        return "node " + _run(["node", "--version"])
    raise KeyError(variant)


def tool_version(variant):
    return _tool_version_cached(variant)


@functools.lru_cache(maxsize=None)
def _lib_version_cached(name):
    if name == "glibc":
        return _run(["getconf", "GNU_LIBC_VERSION"])
    if name == "gmp":
        for hp in ("/usr/include/gmp.h", "/usr/include/x86_64-linux-gnu/gmp.h"):
            p = Path(hp)
            if p.exists():
                s = p.read_text(errors="replace")
                def g(k):
                    m = re.search(r"#define\s+" + k + r"\s+(\d+)", s)
                    return m.group(1) if m else None
                v = [g("__GNU_MP_VERSION"), g("__GNU_MP_VERSION_MINOR"), g("__GNU_MP_VERSION_PATCHLEVEL")]
                if v[0] and v[1]:
                    return ".".join(x for x in v if x)
        return _run(["pacman", "-Q", "gmp"])
    if name == "pcre2":
        p = Path("/usr/include/pcre2.h")
        if p.exists():
            s = p.read_text(errors="replace")
            mj = re.search(r"#define\s+PCRE2_MAJOR\s+(\d+)", s)
            mn = re.search(r"#define\s+PCRE2_MINOR\s+(\d+)", s)
            if mj and mn:
                return mj.group(1) + "." + mn.group(1)
        return _run(["pacman", "-Q", "pcre2"])
    if name == "boost":
        p = Path("/usr/include/boost/version.hpp")
        if p.exists():
            m = re.search(r"#define\s+BOOST_VERSION\s+(\d+)", p.read_text(errors="replace"))
            if m:
                v = int(m.group(1))
                return f"{v // 100000}.{(v // 100) % 1000}.{v % 100}"
        return _run(["pacman", "-Q", "boost"])
    if name == "apr":
        out = _run(["pkg-config", "--modversion", "apr-1"])
        return out if not out.startswith("missing") else _run(["apr-1-config", "--version"])
    if name == "onetbb":
        return _run(["pkg-config", "--modversion", "tbb"])
    if name == "mpzjs":
        p = ROOT / "sources" / "javascript" / "node_modules" / "mpzjs" / "package.json"
        if p.exists():
            try:
                return json.loads(p.read_text()).get("version", "unbekannt")
            except Exception:
                pass
        lock = ROOT / "sources" / "javascript" / "package-lock.json"
        if lock.exists():
            try:
                return json.loads(lock.read_text())["packages"]["node_modules/mpzjs"]["version"]
            except Exception:
                pass
        return "unbekannt"
    raise KeyError(name)


def lib_version(name):
    return _lib_version_cached(name)


def libraries_for(variant, benchmark):
    libs = ["glibc"]
    if benchmark == "pidigits":
        if variant not in ("rust", "rust_opt"):
            libs.append("gmp")
        if variant in ("javascript", "javascript_opt"):
            libs.append("mpzjs")
    if benchmark == "regexredux" and not variant.startswith("javascript"):
        libs.append("pcre2")
    if variant == "c" and benchmark == "binarytrees":
        libs.append("apr")
    if variant in ("cpp", "cpp_opt"):
        if benchmark == "binarytrees":
            libs += ["boost", "onetbb"]
        elif benchmark == "fasta":
            libs.append("boost")
    return libs


def fingerprint_parts(variant, bench, root=ROOT):
    root = Path(root)
    parts = []
    files = source_files(variant, bench, root)
    if not files:
        parts.append("source:FEHLT")
    for p in files:
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        parts.append(f"file:{p.relative_to(root)}:{h}")
    parts.append("tool:" + tool_version(variant))
    for lib in libraries_for(variant, bench):
        parts.append(f"lib:{lib}:{lib_version(lib)}")
    return parts


def fingerprint(variant, bench, root=ROOT):
    txt = "\n".join(fingerprint_parts(variant, bench, root))
    return hashlib.sha256(txt.encode("utf-8")).hexdigest()


def load_cache(root=ROOT):
    """Sammelt (Variante, Benchmark, Fingerabdruck) -> (timings, rss_kb) aus allen Ergebnisdateien."""
    root = Path(root)
    cache = {}
    base = (root / "data") if (root / "data").exists() else root
    files = sorted(base.glob("bench_results*.json"), key=lambda p: (p.stat().st_mtime, p.name))
    for f in files:
        try:
            data = json.loads(f.read_text())
        except Exception:
            continue
        fps = data.get("fingerprints") or {}
        timings = data.get("timings") or {}
        rss = data.get("rss_kb") or {}
        for v, per in fps.items():
            for b, fp in per.items():
                ts = timings.get(v, {}).get(b)
                rs = rss.get(v, {}).get(b)
                if ts and rs and len(ts) > 0:
                    cache[(v, b, fp)] = (list(ts), list(rs))
    return cache

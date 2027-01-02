#!/usr/bin/env python3
"""Gemeinsame Mess-Helfer fuer run_bench_all.py, run_bench.py und run_bench_rustopt.py."""
import os
import platform
import random
import statistics
import subprocess
import time
import json
import hashlib
import tempfile
import sys
from pathlib import Path

import bench_cache
import code_lines
import verify_outputs

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "bench_runner"
ENV = dict(os.environ, LC_ALL="C", LANG="C")
RUNS = 5
MAX_RUNS = 15
SPREAD_LIMIT = 1.25
SHORT_RUN_THRESHOLD = 0.05
SHORT_RUNS = 15
PYTHON_JIT = os.environ.get("PYTHON_JIT", str(Path.home() / ".local/bin/python3.14"))


def _affinity_prefix():
    aff = ENV.get("BENCH_CPU_AFFINITY")
    return ["taskset", "-c", aff] if aff else []


def probe_system():
    out = {"temp_c": None, "cpu_mhz": None, "loadavg1": None}
    try:
        for hw in sorted(Path("/sys/class/hwmon").glob("hwmon*")):
            if (hw / "name").read_text().strip() == "k10temp":
                out["temp_c"] = int((hw / "temp1_input").read_text().strip()) / 1000.0
                break
    except Exception:
        pass
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("cpu MHz"):
                out["cpu_mhz"] = float(line.split(":", 1)[1].strip())
                break
    except Exception:
        pass
    try:
        out["loadavg1"] = os.getloadavg()[0]
    except Exception:
        pass
    return out


def run_once_metrics(version, name, args, stdin_file, out_file=None):
    exe = ROOT / "build" / version / name
    cmd = _affinity_prefix() + [str(RUNNER), str(exe)] + list(args)
    stdin_path = (ROOT / stdin_file) if stdin_file else None
    env = dict(ENV)
    if out_file is not None:
        env["BENCH_STDOUT_FILE"] = str(out_file)
    fh = open(stdin_path, "rb") if stdin_path else subprocess.DEVNULL
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, stdin=fh, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, env=env)
    finally:
        if stdin_path:
            fh.close()
    parts = proc.stdout.strip().split()
    if proc.returncode != 0 or len(parts) < 3:
        raise SystemExit(f"FAIL {version}/{name}: rc={proc.returncode} out={proc.stdout!r} err={proc.stderr!r}")
    dt = float(parts[0])
    rss_kb = int(parts[1])
    code = int(parts[2])
    if code != 0:
        raise SystemExit(f"FAIL target {version}/{name}: exit={code} stderr={proc.stderr[:300]}")
    out = {"seconds": dt, "rss_kb": rss_kb, "user_s": None, "sys_s": None}
    if len(parts) >= 5:
        out["user_s"] = float(parts[3])
        out["sys_s"] = float(parts[4])
    out.update(probe_system())
    return out


def run_once(version, name, args, stdin_file, out_file=None):
    m = run_once_metrics(version, name, args, stdin_file, out_file)
    return m["seconds"], m["rss_kb"]


def measure_instructions(version, name, args, stdin_file):
    """Misst Instruktionen einmalig mit perf stat (None wenn perf nicht verfuegbar)."""
    exe = ROOT / "build" / version / name
    stdin_path = (ROOT / stdin_file) if stdin_file else None
    fh = open(stdin_path, "rb") if stdin_path else subprocess.DEVNULL
    try:
        proc = subprocess.run(["perf", "stat", "-x,", "-e", "instructions:u", "--",
                               str(exe)] + list(args), stdin=fh, stdout=subprocess.DEVNULL,
                              stderr=subprocess.PIPE, text=True, env=ENV)
    except Exception:
        return None
    finally:
        if stdin_path:
            fh.close()
    for line in proc.stderr.splitlines():
        parts = line.strip().split(",")
        if len(parts) >= 3 and parts[2] == "instructions:u":
            try:
                return int(parts[0])
            except ValueError:
                return None
    return None


def bootstrap_ci(values, n_boot=1000, seed=12345, alpha=0.05):
    n = len(values)
    if n < 2:
        mean = values[0] if values else 0.0
        return mean, mean
    rng = random.Random(seed)
    means = []
    for _ in range(n_boot):
        means.append(sum(values[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    lo = means[int((alpha / 2) * n_boot)]
    hi = means[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]
    return lo, hi


def compute_stats(values):
    n = len(values)
    mean = sum(values) / n
    if n > 1:
        sd = statistics.stdev(values)
        ci = 1.96 * sd / (n ** 0.5)
        med = statistics.median(values)
    else:
        sd = ci = 0.0
        med = values[0]
    blo, bhi = bootstrap_ci(values)
    return {
        "n": n, "mean": mean, "stdev": sd, "ci95_low": mean - ci, "ci95_high": mean + ci,
        "bootstrap_ci95_low": blo, "bootstrap_ci95_high": bhi,
        "median": med, "min": min(values), "max": max(values),
        "relative_spread": max(values) / min(values) if min(values) > 0 else None,
    }


def collect_environment():
    def read(path):
        try:
            return Path(path).read_text().strip()
        except OSError:
            return None
    cpu = read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor")
    model = None
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    mhz = None
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("cpu MHz"):
                mhz = float(line.split(":", 1)[1].strip())
                break
    except Exception:
        pass
    boost = read("/sys/devices/system/cpu/cpufreq/boost")
    temp_c = None
    try:
        for hw in sorted(Path("/sys/class/hwmon").glob("hwmon*")):
            if (hw / "name").read_text().strip() == "k10temp":
                temp_c = int((hw / "temp1_input").read_text().strip()) / 1000.0
                break
    except Exception:
        pass
    startup = None
    samples = []
    try:
        for _ in range(3):
            pr = subprocess.run([str(RUNNER), "/bin/true"], stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, timeout=10)
            samples.append(float(pr.stdout.split()[0]))
        startup = statistics.median(samples)
    except Exception:
        pass
    # Startaufwand je Laufzeitumgebung (Median aus 3 Aufrufen ueber bench_runner)
    def cmd_startup(cmd, extra_env=None):
        vals = []
        env = dict(ENV)
        if extra_env:
            env.update(extra_env)
        for _ in range(3):
            try:
                pr = subprocess.run([str(RUNNER)] + cmd, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    text=True, timeout=5, env=env)
                vals.append(float(pr.stdout.split()[0]))
            except Exception:
                pass
        return statistics.median(vals) if vals else None
    py_bin = PYTHON_JIT if Path(PYTHON_JIT).exists() else "python3"
    startup_by_runtime = {
        "compiled": startup,
        "python_jit": cmd_startup([py_bin, "-OO", "-c", "pass"], {"PYTHON_JIT": "1"}),
        "node": cmd_startup(["node", "-e", "0"]),
    }
    try:
        affinity = sorted(os.sched_getaffinity(0))
    except Exception:
        affinity = None
    return {
        "cpu_model": model,
        "cpu_count": os.cpu_count(),
        "cpu_mhz": mhz,
        "boost": boost,
        "cpu_temp_c": temp_c,
        "governor": cpu,
        "loadavg": list(os.getloadavg()),
        "affinity": affinity,
        "affinity_requested": ENV.get("BENCH_CPU_AFFINITY"),
        "kernel": platform.release(),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "startup_overhead_true_s": startup,
        "startup_overhead_by_runtime_s": startup_by_runtime,
        "cgroup_memory_peak_supported": Path("/sys/fs/cgroup/memory.peak").exists(),
    }


def _subset_results(results, variant):
    sub = {}
    variant_maps = ("timings", "rss_kb", "cpu_user_s", "cpu_sys_s", "run_temp_c",
                    "run_loadavg1", "status", "fingerprints", "output_sha256",
                    "output_verified", "code_lines")
    for k, v in results.items():
        if k == "versions":
            sub[k] = [variant]
        elif k in variant_maps:
            sub[k] = {variant: v[variant]} if isinstance(v, dict) and variant in v else {}
        elif k in ("means", "stats") and isinstance(v, dict):
            inner = {}
            for kk, vv in v.items():
                if isinstance(vv, dict) and variant in vv:
                    inner[kk] = {variant: vv[variant]}
                else:
                    inner[kk] = vv
            sub[k] = inner
        else:
            sub[k] = v
    return sub


def run_suite(VERSIONS, BENCHMARKS, argv, default_out="bench_results_python_js_opt.json", variant_outputs=None):
    args_cli = list(argv)
    FORCE = "--force" in args_cli
    WARMUP = "--no-warmup" not in args_cli
    VERIFY_OUTPUTS = "--no-verify-outputs" not in args_cli
    selected_variants = None
    positional = []
    i = 0
    while i < len(args_cli):
        a = args_cli[i]
        if a == "--variants":
            if i + 1 >= len(args_cli):
                raise SystemExit("--variants erwartet eine kommagetrennte Variantenliste")
            selected_variants = args_cli[i + 1].split(",")
            i += 2
            continue
        if a.startswith("--variants="):
            selected_variants = a.split("=", 1)[1].split(",")
        elif not a.startswith("--"):
            positional.append(a)
        i += 1
    ALL_VERSIONS = list(VERSIONS)
    if selected_variants is not None:
        selected_variants = [v.strip() for v in selected_variants if v.strip()]
        unknown = [v for v in selected_variants if v not in ALL_VERSIONS]
        if unknown:
            raise SystemExit(f"unbekannte Variante(n): {', '.join(unknown)}")
        ACTIVE_VERSIONS = [v for v in ALL_VERSIONS if v in selected_variants]
    else:
        ACTIVE_VERSIONS = ALL_VERSIONS
    out_json = (ROOT / positional[0]) if positional else (ROOT / "data" / default_out)

    previous = {}
    if out_json.exists():
        try:
            previous = json.loads(out_json.read_text())
        except Exception:
            previous = {}

    prev_fp = previous.get("fingerprints", {})
    fingerprints = {
        v: {
            name: prev_fp.get(v, {}).get(name)
            if v not in ACTIVE_VERSIONS and prev_fp.get(v, {}).get(name)
            else bench_cache.fingerprint(v, name, ROOT)
            for name, *_ in BENCHMARKS
        }
        for v in ALL_VERSIONS
    }
    cache = {} if FORCE else bench_cache.load_cache(ROOT)

    results = {
        "runs": RUNS,
        "versions": ALL_VERSIONS,
        "timings": {v: {b[0]: [] for b in BENCHMARKS} for v in ALL_VERSIONS},
        "rss_kb": {v: {b[0]: [] for b in BENCHMARKS} for v in ALL_VERSIONS},
        "cpu_user_s": {v: {b[0]: [] for b in BENCHMARKS} for v in ALL_VERSIONS},
        "cpu_sys_s": {v: {b[0]: [] for b in BENCHMARKS} for v in ALL_VERSIONS},
        "run_temp_c": {v: {b[0]: [] for b in BENCHMARKS} for v in ALL_VERSIONS},
        "run_loadavg1": {v: {b[0]: [] for b in BENCHMARKS} for v in ALL_VERSIONS},
        "fingerprints": fingerprints,
        "status": {v: {} for v in ALL_VERSIONS},
        "meta": {},
    }
    _cl = code_lines.compute(variants=ALL_VERSIONS, benchmarks=[b[0] for b in BENCHMARKS])["variants"]
    results["code_lines"] = {
        v: {n: _cl[v]["benchmarks"][n] for n, *_ in BENCHMARKS} for v in ALL_VERSIONS
    }
    results["code_lines_source"] = "measured"

    pending = set()
    for name, *_ in BENCHMARKS:
        for v in ALL_VERSIONS:
            if v not in ACTIVE_VERSIONS:
                for field in ("timings", "rss_kb", "cpu_user_s", "cpu_sys_s",
                              "run_temp_c", "run_loadavg1"):
                    values = previous.get(field, {}).get(v, {}).get(name, [])
                    results[field][v][name] = list(values)
                results["status"][v][name] = previous.get("status", {}).get(v, {}).get(name, "cached")
                continue
            entry = cache.get((v, name, fingerprints[v][name]))
            if entry and len(entry[0]) >= RUNS and len(entry[1]) >= 1:
                results["timings"][v][name] = list(entry[0])
                results["rss_kb"][v][name] = list(entry[1])
                results["status"][v][name] = "cached"
            else:
                results["status"][v][name] = "pending"
                pending.add((v, name))


    OUTPUT_REF = {}
    _ov = ROOT / "data" / "output_verification.json"
    if _ov.exists():
        try:
            OUTPUT_REF = json.loads(_ov.read_text())
        except Exception:
            OUTPUT_REF = {}
    results["output_sha256"] = dict(previous.get("output_sha256", {}))
    results["output_verified"] = dict(previous.get("output_verified", {}))
    for extra in ("rss_parent_kb", "rss_method"):
        if extra in previous:
            results[extra] = previous[extra]
    results["environment"] = collect_environment()


    def sha256_file(path):
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()


    def save():
        means = {"timings": {v: {} for v in VERSIONS}, "rss_mib": {v: {} for v in VERSIONS}}
        stats = {"timings": {v: {} for v in VERSIONS}, "rss_mib": {v: {} for v in VERSIONS}}
        for name, args, stdin_file, desc in BENCHMARKS:
            results["meta"][name] = {"args": args, "stdin": stdin_file, "desc": desc}
            for v in VERSIONS:
                ts = results["timings"][v][name]
                rs = results["rss_kb"][v][name]
                if ts:
                    means["timings"][v][name] = sum(ts) / len(ts)
                    stats["timings"][v][name] = compute_stats(ts)
                if rs:
                    rss_mib = [kb / 1024.0 for kb in rs]
                    means["rss_mib"][v][name] = sum(rss_mib) / len(rss_mib)
                    stats["rss_mib"][v][name] = compute_stats(rss_mib)
        results["means"] = means
        results["stats"] = stats
        out_json.write_text(json.dumps(results, indent=2))
        if variant_outputs:
            for variant, rel in variant_outputs.items():
                if variant not in ACTIVE_VERSIONS:
                    continue
                sub_path = Path(rel)
                if not sub_path.is_absolute():
                    sub_path = ROOT / sub_path
                sub_path.parent.mkdir(parents=True, exist_ok=True)
                sub_path.write_text(json.dumps(_subset_results(results, variant), indent=2))


    save()
    if selected_variants is not None:
        print(f"[variants] nur {', '.join(ACTIVE_VERSIONS)}; uebrige Varianten bleiben erhalten", flush=True)
    cached_count = sum(1 for v in ACTIVE_VERSIONS for n, *_ in BENCHMARKS if results["status"][v][n] == "cached")
    print(f"[cache] {cached_count} Tests unveraendert uebernommen, {len(pending)} neu zu messen"
          + (" (--force)" if FORCE else ""), flush=True)
    for v in ACTIVE_VERSIONS:
        for name, *_ in BENCHMARKS:
            if results["status"][v][name] != "cached":
                print(f"[cache] neu messen: {v}/{name}", flush=True)

    # Ein Aufwärmlauf je neuem Test (nicht gewertet)
    if WARMUP and pending:
        print(f"[warmup] {len(pending)} Tests", flush=True)
        for v in ACTIVE_VERSIONS:
            for name, args, stdin_file, desc in BENCHMARKS:
                if (v, name) in pending:
                    if VERIFY_OUTPUTS:
                        with tempfile.NamedTemporaryFile(dir="/tmp", delete=False) as tf:
                            tmp = Path(tf.name)
                        try:
                            run_once(v, name, args, stdin_file, tmp)
                            h = sha256_file(tmp)
                        finally:
                            tmp.unlink(missing_ok=True)
                        results["output_sha256"].setdefault(v, {})[name] = h
                        results["output_verified"].setdefault(v, {})[name] = verify_outputs.compare_hash(
                            name, v, h, OUTPUT_REF)
                        save()
                    else:
                        run_once(v, name, args, stdin_file)

    for run in range(RUNS):
        order = ACTIVE_VERSIONS[run % len(ACTIVE_VERSIONS):] + ACTIVE_VERSIONS[:run % len(ACTIVE_VERSIONS)]
        for name, args, stdin_file, desc in BENCHMARKS:
            for version in order:
                if (version, name) not in pending:
                    continue
                m = run_once_metrics(version, name, args, stdin_file)
                dt, rss_kb = m["seconds"], m["rss_kb"]
                results["timings"][version][name].append(dt)
                results["rss_kb"][version][name].append(rss_kb)
                if m.get("user_s") is not None:
                    results["cpu_user_s"][version][name].append(m["user_s"])
                    results["cpu_sys_s"][version][name].append(m["sys_s"])
                results["run_temp_c"][version][name].append(m.get("temp_c"))
                results["run_loadavg1"][version][name].append(m.get("loadavg1"))
                if len(results["timings"][version][name]) == RUNS:
                    results["status"][version][name] = "measured"
                save()
                print(f"run {run+1}/{RUNS} {name:14s} {version:5s} {dt:8.4f}s {rss_kb/1024.0:8.1f} MiB", flush=True)

    # Ausreißerbehandlung: Tests mit max/min > SPREAD_LIMIT bis MAX_RUNS nachmessen
    for run in range(RUNS, MAX_RUNS):
        noisy = []
        for v in ACTIVE_VERSIONS:
            for name, *_ in BENCHMARKS:
                if (v, name) in pending:
                    ts = results["timings"][v][name]
                    if len(ts) < MAX_RUNS and min(ts) > 0 and max(ts) / min(ts) > SPREAD_LIMIT:
                        noisy.append((v, name))
        if not noisy:
            break
        for v, name in noisy:
            args, stdin_file = next((a, s) for n, a, s, d in BENCHMARKS if n == name)
            m = run_once_metrics(v, name, args, stdin_file)
            dt, rss_kb = m["seconds"], m["rss_kb"]
            results["timings"][v][name].append(dt)
            results["rss_kb"][v][name].append(rss_kb)
            if m.get("user_s") is not None:
                results["cpu_user_s"][v][name].append(m["user_s"])
                results["cpu_sys_s"][v][name].append(m["sys_s"])
            save()
            ts = results["timings"][v][name]
            print(f"extra {run+1}/{MAX_RUNS} {name:14s} {v:5s} {dt:8.4f}s spread={max(ts)/min(ts):.2f}", flush=True)

    # Sehr kurze Benchmarks (< 50 ms) automatisch bis auf 15 Laeufe verlaengern
    for run in range(MAX_RUNS):
        short = []
        for v in ACTIVE_VERSIONS:
            for name, *_ in BENCHMARKS:
                if (v, name) in pending:
                    ts = results["timings"][v][name]
                    if len(ts) < SHORT_RUNS and min(ts) > 0 and sum(ts) / len(ts) < SHORT_RUN_THRESHOLD:
                        short.append((v, name))
        if not short:
            break
        for v, name in short:
            args, stdin_file = next((a, s) for n, a, s, d in BENCHMARKS if n == name)
            m = run_once_metrics(v, name, args, stdin_file)
            dt, rss_kb = m["seconds"], m["rss_kb"]
            results["timings"][v][name].append(dt)
            results["rss_kb"][v][name].append(rss_kb)
            if m.get("user_s") is not None:
                results["cpu_user_s"][v][name].append(m["user_s"])
                results["cpu_sys_s"][v][name].append(m["sys_s"])
            save()
            ts = results["timings"][v][name]
            print(f"short {len(ts)}/{SHORT_RUNS} {name:14s} {v:5s} {dt:8.4f}s", flush=True)

    results["environment_end"] = collect_environment()
    save()

    print("--- MEANS ---")
    for name, *_ in BENCHMARKS:
        t = results["means"]["timings"]
        m = results["means"]["rss_mib"]
        print(name, " ".join(f"{v}={t[v][name]:.4f}s/{m[v][name]:.1f}MiB" for v in ACTIVE_VERSIONS))

    if pending:
        bad = [(v, b, results["output_verified"].get(v, {}).get(b))
               for v, b in pending if results["output_verified"].get(v, {}).get(b) is False]
        if bad:
            print("[verify] WARNUNG: abweichende Ausgaben:", bad, flush=True)
        else:
            print("[verify] Ausgabe-Hashes der geänderten Tests gespeichert", flush=True)


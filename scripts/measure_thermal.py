#!/usr/bin/env python3
"""Misst Temperatur- und Dauerlastverhalten (3 aufeinanderfolgende Läufe je Variante)."""
import json, statistics, threading, time
from pathlib import Path
import bench_common

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "thermal_results.json"
BENCH = "fannkuchredux"
VERSIONS = ["rust_opt", "blood_opt", "csharp_opt", "c_opt", "cpp_opt", "go_opt", "goose_opt"]
RUNS = 3


def find_temp():
    for hw in sorted(Path("/sys/class/hwmon").glob("hwmon*")):
        try:
            if (hw / "name").read_text().strip() == "k10temp":
                return hw / "temp1_input"
        except OSError:
            pass
    return None


def read_temp(path):
    try:
        return int(path.read_text().strip()) / 1000.0
    except Exception:
        return None


def read_mhz():
    vals = []
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("cpu MHz"):
                vals.append(float(line.split(":", 1)[1].strip()))
    except Exception:
        pass
    return statistics.mean(vals) if vals else None


def main():
    meta = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())["meta"][BENCH]
    args, stdin_file = meta["args"], meta["stdin"]
    tpath = find_temp()
    out = {"benchmark": BENCH, "args": args, "runs_per_variant": RUNS,
           "method": "3 direkt aufeinanderfolgende Läufe je optimierter Variante; Temperatur (k10temp) und CPU-MHz alle 0,2 s gesampelt; Drift = (letzter Lauf / erster Lauf - 1) x 100.",
           "variants": {}}
    for v in VERSIONS:
        samples_t, samples_f = [], []
        stop = False
        def sampler():
            while not stop:
                t = read_temp(tpath) if tpath else None
                m = read_mhz()
                if t is not None:
                    samples_t.append(t)
                if m is not None:
                    samples_f.append(m)
                time.sleep(0.2)
        th = threading.Thread(target=sampler, daemon=True)
        th.start()
        times = []
        rss = []
        for i in range(RUNS):
            m = bench_common.run_once_metrics(v, BENCH, args, stdin_file)
            times.append(m["seconds"])
            rss.append(m["rss_kb"] / 1024.0)
            print(f"{v:12s} Lauf {i+1}/{RUNS}: {m['seconds']:.3f}s  Temp {samples_t[-1] if samples_t else float('nan'):.1f}C", flush=True)
        stop = True
        th.join(timeout=1.0)
        start_t = samples_t[0] if samples_t else None
        end_t = samples_t[-1] if samples_t else None
        max_t = max(samples_t) if samples_t else None
        drift = (times[-1] / times[0] - 1.0) * 100.0 if times[0] > 0 else None
        out["variants"][v] = {
            "runs_s": times, "rss_mib": rss,
            "mean_s": statistics.mean(times),
            "temp_start_c": start_t, "temp_end_c": end_t, "temp_max_c": max_t,
            "temp_rise_c": (end_t - start_t) if start_t is not None and end_t is not None else None,
            "mhz_mean": statistics.mean(samples_f) if samples_f else None,
            "mhz_min": min(samples_f) if samples_f else None,
            "mhz_max": max(samples_f) if samples_f else None,
            "drift_pct": drift,
        }
        OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("geschrieben:", OUT)

if __name__ == "__main__":
    main()
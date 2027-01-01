#!/usr/bin/env python3
"""Misst Energieverbrauch und Performance pro Watt (RAPL/powercap) fuer Tests.

Liest die Energie vor/nach jedem Lauf aus /sys/class/powercap/intel-rapl:* (bevorzugt
package-0). energy_uj ist auf vielen Systemen nur fuer root lesbar; ohne Leserecht wird
keine Schaetzung erfunden, sondern available=false geschrieben.
Mit Root-Rechten:  sudo python3 measure_energy.py --tests binarytrees,mandelbrot,...

Ausgabe: energy_results.json (Struktur: tests -> benchmarks -> variants)
"""
import argparse, json, statistics
from pathlib import Path
import bench_common

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "energy_results.json"
VERSIONS = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt", "blood_orig", "blood",
            "goose", "goose_opt", "go", "go_opt", "csharp", "csharp_opt",
            "python_jit", "python_opt", "javascript", "javascript_opt"]
RAPL = Path("/sys/class/powercap")


def read_uj(path):
    return int(path.read_text().strip())


def find_domains():
    domains = []
    if not RAPL.exists():
        return domains
    for d in sorted(RAPL.glob("intel-rapl:*")):
        name_f, energy_f, max_f = d / "name", d / "energy_uj", d / "max_energy_range_uj"
        if not (name_f.exists() and energy_f.exists()):
            continue
        name = name_f.read_text().strip() if name_f.exists() else d.name
        readable, reason = True, None
        try:
            read_uj(energy_f)
        except OSError as exc:
            readable = False
            reason = f"{energy_f}: {exc.strerror or exc}"
        domains.append({"path": str(d), "name": name, "energy_path": str(energy_f),
                        "max_path": str(max_f) if max_f.exists() else None,
                        "readable": readable, "reason": reason})
    return domains


def energy_delta(domain, before, after):
    delta = after - before
    max_f = Path(domain["max_path"]) if domain.get("max_path") else None
    if delta < 0 and max_f and max_f.exists():
        try:
            delta += read_uj(max_f)
        except OSError:
            pass
    return delta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests", default="binarytrees", help="kommagetrennte Benchmarks")
    ap.add_argument("--runs", type=int, default=2)
    args_cli = ap.parse_args()
    tests = [t.strip() for t in args_cli.tests.split(",") if t.strip()]
    domains = find_domains()
    readable = [d for d in domains if d["readable"]]
    package = next((d for d in readable if d["name"] == "package-0"), None) or (readable[0] if readable else None)
    if package is None:
        reasons = [d["reason"] for d in domains if d.get("reason")] or ["keine RAPL-Domains unter /sys/class/powercap gefunden"]
        payload = {"available": False, "reason": "; ".join(reasons), "domains": domains,
                   "hint": "energy_uj ist nur fuer root lesbar: sudo python3 measure_energy.py --tests binarytrees,mandelbrot && python3 bench_pipeline.py --site"}
        OUT.write_text(json.dumps(payload, indent=2) + "
", encoding="utf-8")
        print("Energie nicht verfuegbar:", payload["reason"])
        return
    meta_all = json.loads((ROOT / "bench_results_python_js_opt.json").read_text())["meta"]
    payload = {"available": True, "method": "RAPL-package-Energie um den bench_runner-Lauf, 2 Laeufe, Median; Leistung = Energie / Wall-Zeit; Performance pro Watt = 1 / (Wall-Zeit x Energie), normiert auf besten Wert = 100.",
               "tests": tests, "benchmarks": {}}
    e_path = Path(package["energy_path"])
    for bench in tests:
        meta = meta_all[bench]
        argv, stdin_file = meta["args"], meta["stdin"]
        entry = {"args": argv, "stdin": stdin_file, "variants": {}}
        for v in VERSIONS:
            rows = []
            for run in range(args_cli.runs):
                e0 = read_uj(e_path)
                m = bench_common.run_once_metrics(v, bench, argv, stdin_file)
                e1 = read_uj(e_path)
                e_j = energy_delta(package, e0, e1) / 1_000_000.0
                wall = m["seconds"]
                rows.append({"wall_s": wall, "energy_j": e_j, "power_w": e_j / wall if wall > 0 else None,
                             "cpu_s": (m["user_s"] + m["sys_s"]) if m["user_s"] is not None else None})
                print(f"{bench:12s} {v:14s} Lauf {run+1}/{args_cli.runs}: {wall:7.3f}s {e_j:7.2f} J", flush=True)
            wall = statistics.median([r["wall_s"] for r in rows])
            ej = statistics.median([r["energy_j"] for r in rows])
            pw = statistics.median([r["power_w"] for r in rows if r["power_w"] is not None])
            entry["variants"][v] = {"runs": rows, "wall_median_s": wall, "energy_median_j": ej,
                                    "power_median_w": pw, "score_raw": 1.0 / (wall * ej) if wall > 0 and ej > 0 else None}
        best = max((r["score_raw"] for r in entry["variants"].values() if r["score_raw"] is not None), default=None)
        if best:
            for r in entry["variants"].values():
                r["perf_per_watt_rel"] = (r["score_raw"] / best * 100.0) if r["score_raw"] is not None else None
        payload["benchmarks"][bench] = entry
        OUT.write_text(json.dumps(payload, indent=2) + "
", encoding="utf-8")
    print("geschrieben:", OUT)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Misst Energieverbrauch und Performance pro Watt (RAPL/powercap) fuer Tests.

Liest die Energie vor/nach jedem Lauf aus /sys/class/powercap/intel-rapl:* (bevorzugt
package-0). energy_uj ist auf vielen Systemen nur fuer root lesbar; ohne Leserecht wird
keine Schaetzung erfunden und eine vorhandene echte Messung nicht ueberschrieben.
Mit Root-Rechten:  sudo python3 measure_energy.py --tests binarytrees,mandelbrot,...
Vorhandene Tests in energy_results.json bleiben erhalten; neue Tests werden ergaenzt.

Ausgabe: energy_results.json (Struktur: tests -> benchmarks -> variants)
"""
import argparse
import json
import statistics
from pathlib import Path

import bench_common

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "energy_results.json"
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


def load_existing():
    if not OUT.exists():
        return None
    try:
        d = json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not d.get("available") or not isinstance(d.get("benchmarks"), dict):
        return None
    return d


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
        existing = load_existing()
        if existing:
            print("Energie nicht messbar (", "; ".join(reasons), ") – vorhandene energy_results.json bleibt unverändert.")
            print("Fuer weitere Tests mit Root-Rechten: sudo python3 measure_energy.py --tests",
                  ",".join(tests))
            return 1
        payload = {"available": False, "reason": "; ".join(reasons), "domains": domains,
                   "hint": "energy_uj ist nur fuer root lesbar: sudo python3 measure_energy.py --tests binarytrees,mandelbrot && python3 bench_pipeline.py --site"}
        OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print("Energie nicht verfuegbar:", payload["reason"])
        return 0
    meta_all = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())["meta"]
    old = load_existing() or {}
    payload = {
        "available": True,
        "method": ("RAPL-package-Energie um den bench_runner-Lauf, 2 Laeufe, Median; "
                   "Leistung = Energie / Wall-Zeit; Performance pro Watt = 1 / (Wall-Zeit x Energie), "
                   "normiert auf besten Wert = 100."),
        "tests": list(old.get("tests") or []),
        "benchmarks": dict(old.get("benchmarks") or {}),
    }
    e_path = Path(package["energy_path"])
    for bench in tests:
        if bench not in meta_all:
            print("Unbekannter Benchmark:", bench)
            continue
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
        if bench not in payload["tests"]:
            payload["tests"].append(bench)
        OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print("geschrieben:", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
#!/usr/bin/env python3
"""Misst Energieverbrauch und Performance pro Watt (RAPL/powercap) am Benchmark binarytrees.

Liest die Energie vor/nach jedem Lauf aus /sys/class/powercap/intel-rapl:* (bevorzugt
package-0). energy_uj ist auf vielen Systemen nur fuer root lesbar; ohne Leserecht wird
keine Schaetzung erfunden, sondern energy_results.json mit available=false geschrieben.
Dann mit Root-Rechten ausfuehren:  sudo python3 measure_energy.py

Ausgabe: energy_results.json
"""
import json
import os
import statistics
from pathlib import Path

import bench_common

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "energy_results.json"
BENCH = "binarytrees"
VERSIONS = ["c", "c_opt", "cpp", "cpp_opt", "rust", "rust_opt",
            "blood_orig", "blood", "goose", "goose_opt", "go", "go_opt",
            "csharp", "csharp_opt", "python_jit", "python_opt",
            "javascript", "javascript_opt"]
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
        try:
            name = name_f.read_text().strip()
        except OSError:
            name = d.name
        readable = True
        reason = None
        try:
            read_uj(energy_f)
        except OSError as exc:
            readable = False
            reason = f"{energy_f}: {exc.strerror or exc}"
        domains.append({
            "path": str(d), "name": name, "energy_path": str(energy_f),
            "max_path": str(max_f) if max_f.exists() else None,
            "readable": readable, "reason": reason,
        })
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
    domains = find_domains()
    readable = [d for d in domains if d["readable"]]
    package = next((d for d in readable if d["name"] == "package-0"), None)
    if package is None and readable:
        package = readable[0]
    if package is None:
        reasons = [d["reason"] for d in domains if d.get("reason")] or ["keine RAPL-Domains unter /sys/class/powercap gefunden"]
        payload = {
            "available": False,
            "reason": "; ".join(reasons),
            "domains": domains,
            "hint": "energy_uj ist nur fuer root lesbar. Fuer eine echte Messung: sudo python3 measure_energy.py && python3 bench_pipeline.py --site",
            "benchmark": BENCH,
        }
        OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print("Energie nicht verfuegbar:", payload["reason"])
        print("geschrieben:", OUT)
        return

    meta = json.loads((ROOT / "bench_results_python_js_opt.json").read_text())["meta"][BENCH]
    args, stdin_file = meta["args"], meta["stdin"]
    results = {"available": True, "domain": package, "benchmark": BENCH, "args": args,
               "method": "RAPL-package-Energie um den bench_runner-Lauf (binarytrees 21), 2 Laeufe, Median; "
                         "Leistung = Energie / Wall-Zeit; Performance pro Watt = 1 / (Wall-Zeit x Energie), "
                         "normiert auf den besten Wert = 100.",
               "variants": {}}
    e_path = Path(package["energy_path"])
    for v in VERSIONS:
        rows = []
        for run in range(2):
            e0 = read_uj(e_path)
            m = bench_common.run_once_metrics(v, BENCH, args, stdin_file)
            e1 = read_uj(e_path)
            e_j = energy_delta(package, e0, e1) / 1_000_000.0
            wall = m["seconds"]
            rows.append({"wall_s": wall, "energy_j": e_j,
                         "power_w": e_j / wall if wall > 0 else None,
                         "cpu_s": (m["user_s"] + m["sys_s"]) if m["user_s"] is not None else None})
            print(f"{v:14s} Lauf {run+1}/2: {wall:7.3f}s {e_j:7.2f} J {e_j/wall if wall>0 else 0:6.1f} W", flush=True)
        wall = statistics.median([r["wall_s"] for r in rows])
        ej = statistics.median([r["energy_j"] for r in rows])
        pw = statistics.median([r["power_w"] for r in rows if r["power_w"] is not None])
        results["variants"][v] = {"runs": rows, "wall_median_s": wall, "energy_median_j": ej,
                                  "power_median_w": pw, "score_raw": 1.0 / (wall * ej) if wall > 0 and ej > 0 else None}
    best = max((r["score_raw"] for r in results["variants"].values() if r["score_raw"] is not None), default=None)
    if best:
        for r in results["variants"].values():
            r["perf_per_watt_rel"] = (r["score_raw"] / best * 100.0) if r["score_raw"] is not None else None
    OUT.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print("geschrieben:", OUT)


if __name__ == "__main__":
    main()

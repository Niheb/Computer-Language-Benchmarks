#!/usr/bin/env python3
"""Konsistenzpruefung: Output-Verifikation, Manifest-Hashes, Matrix, Website/Bericht."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    errors = []
    warnings = []
    ov = json.loads((ROOT / "data" / "output_verification.json").read_text())
    for b, vs in ov.items():
        for v, e in vs.items():
            if e.get("status") != "ok":
                errors.append(f"output_verification: {b}/{v} status={e.get('status')}")
    for f in ("bench_results_python_js_opt.json",):
        d = json.loads((ROOT / "data" / f).read_text())
        for v, per in d.get("output_verified", {}).items():
            for b, ok in per.items():
                if ok is False:
                    errors.append(f"output_verified false: {f} {v}/{b}")
        variants = set(d["versions"])
        cl = json.loads((ROOT / "data" / "code_lines.json").read_text())["variants"]
        for v in variants:
            if v not in cl:
                errors.append(f"code_lines fehlt Variante {v}")
        matrix = json.loads((ROOT / "data" / "optimization_matrix.json").read_text())
        for b, per in matrix.items():
            for v in variants:
                key = "blood_orig" if v == "blood_orig" else v
                if key not in per:
                    errors.append(f"optimization_matrix fehlt {b}/{v}")
        for svg in ("boxplot_unoptimiert_native.svg", "boxplot_unoptimiert_runtime.svg",
                    "boxplot_optimiert_native.svg", "boxplot_optimiert_runtime.svg",
                    "code_lines.svg", "scaling_native.svg", "scaling_runtime.svg",
                    "compiler_comparison.svg", "goose_compiler_comparison.svg"):
            if not (ROOT / "figures" / svg).exists():
                errors.append(f"fehlende Grafik: {svg}")
        for f2 in ("benchmark_results.html", "benchmark_results.en.html",
                   "BENUTZERHANDBUCH.html", "BENUTZERHANDBUCH.en.html"):
            if not (ROOT / "docs" / f2).exists():
                errors.append(f"fehlende Ausgabe: docs/{f2}")
        for f2 in ("results/index.html", "results/index.en.html",
                   "results/result.html", "results/result.en.html"):
            if not (ROOT / f2).exists():
                errors.append(f"fehlende Ausgabe: {f2}")
        if not (ROOT / "data" / "i18n_en.json").exists():
            errors.append("fehlender Uebersetzungskatalog: i18n_en.json")
    man = json.loads((ROOT / "data" / "measurement_manifest.json").read_text())
    for f in man.get("data_files", []):
        p = ROOT / f["file"]
        if not p.exists():
            errors.append(f"Manifest-Datei fehlt: {f['file']}")
        elif sha256(p) != f["sha256"]:
            errors.append(f"Manifest-Hash veraltet: {f['file']}")
    env = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text()).get("environment", {})
    if env.get("governor") not in (None, "performance"):
        warnings.append(f"CPU-Governor ist {env.get('governor')!r} (nicht 'performance')")
    if not env.get("cgroup_memory_peak_supported"):
        warnings.append("cgroup-v2 memory.peak nicht verfuegbar; PSS-Fallback aktiv")
    for w in warnings:
        print("WARNUNG:", w)
    if errors:
        for e in errors:
            print("FEHLER:", e)
        sys.exit(1)
    print("Konsistenzprüfung OK:", len(ov), "Benchmarks,", len(man.get("data_files", [])), "Manifest-Dateien")


if __name__ == "__main__":
    main()

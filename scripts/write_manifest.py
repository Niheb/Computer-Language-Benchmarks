#!/usr/bin/env python3
"""Schreibt measurement_manifest.json mit Toolchain-, Git- und Dateiinformationen."""
import datetime
import hashlib
import json
import subprocess
from pathlib import Path

import bench_cache
import bench_common

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DOCS = ROOT / "docs"


def cmd_out(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip().splitlines()[0]
    except Exception:
        return None


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_commit():
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                           text=True, timeout=10)
        if r.returncode == 0:
            return r.stdout.strip()
    except Exception:
        pass
    return None


def main():
    variants = ["c", "c_opt", "rust", "rust_opt", "blood", "blood_opt", "goose", "goose_opt", "go", "go_opt", "cpp", "cpp_opt",
                "csharp", "csharp_opt", "python_jit", "python_opt", "javascript", "javascript_opt"]
    tools = {v: bench_cache.tool_version(v) for v in variants}
    tools["clang"] = cmd_out(["clang", "--version"])
    libs = {}
    for name in ("glibc", "gmp", "pcre2", "boost", "apr", "onetbb", "mpzjs"):
        try:
            libs[name] = bench_cache.lib_version(name)
        except Exception:
            libs[name] = None
    files = []
    for pattern in ("bench_results*.json", "scaling_results.json", "compiler_comparison.json",
                    "goose_compiler_comparison.json", "goose_significance.json",
                    "optimization_matrix.json", "code_lines.json", "output_verification.json",
                    "jit_verification.json", "rss_tree_verification.json", "compile_times.json", "output_tokens.json", "extra_metrics.json", "parallelism.json", "parallel_scaling.json", "energy_results.json", "extended_metrics.json", "binary_metrics.json", "compile_breakdown.json", "hw_counters.json", "thermal_results.json", "llm_results.json", "insights.json"):
        for p in sorted(DATA.glob(pattern)):
            files.append({"file": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha256(p)})
    env = bench_common.collect_environment()
    data = {
        "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "git_commit": git_commit(),
        "worktree_dirty": bool(subprocess.run(["git", "status", "--porcelain"], cwd=ROOT,
                                              capture_output=True, text=True).stdout.strip())
        if (ROOT / ".git").exists() else None,
        "environment": env,
        "tools": tools,
        "libraries": libs,
        "data_files": files,
        "historical_series_note": (
            "Serien 01-13 wurden mit frueheren Toolchain-/Bibliotheksstaenden gemessen; "
            "die exakten Versionen dieser historischen Laeufe wurden nicht separat archiviert. "
            "Dieses Manifest beschreibt den aktuellen Stand (Serie 14 sowie Scaling-/Compiler-Messungen)."
        ),
    }
    (DATA / "measurement_manifest.json").write_text(json.dumps(data, indent=2) + "\n")
    bt = chr(96)
    lines = ["[options=\"header\",cols=\"2,3\"]", "|===",
             "| Feld | Wert",
             f"| Git-Commit | {bt}{data['git_commit']}{bt} |",
             f"| Erzeugt | {data['generated_at']} |",
             f"| CPU | {env.get('cpu_model')} ({env.get('cpu_count')} Threads, Governor {env.get('governor')}, Boost {env.get('boost')}, {env.get('cpu_temp_c')} °C) |",
             f"| Kernel | {env.get('kernel')} |",
             "|===", "",
             "[options=\"header\",cols=\"2,3\"]", "|===",
             "| Werkzeug/Variante | Version"]
    for k, v in data["tools"].items():
        lines.append(f"| {k} | {bt}{str(v).replace(chr(10), chr(32)).replace(chr(124), chr(92)+chr(124))}{bt} |")
    lines += ["|===", "",
              "[options=\"header\",cols=\"2,3\"]", "|===",
              "| Bibliothek | Version"]
    for k, v in data["libraries"].items():
        if v:
            lines.append(f"| {k} | {bt}{str(v).replace(chr(10), chr(32)).replace(chr(124), chr(92)+chr(124))}{bt} |")
    lines += ["|===", "",
              f"Historische Messreihen: {data['historical_series_note']}", "",
              "Rohdaten-Snapshots (SHA-256):", "",
              "[options=\"header\",cols=\"3,1,4\"]", "|===",
              "| Datei | Bytes | SHA-256"]
    for f in data["data_files"]:
        lines.append(f"| {bt}{f['file']}{bt} | {f['bytes']} | {bt}{f['sha256']}{bt} |")
    lines.append("|===")
    lines = [ln[:-1] if ln.startswith("|") and ln.endswith("|") and not ln.startswith("|===") else ln for ln in lines]
    (DOCS / "manifest_table.adoc").write_text("\n".join(lines) + "\n")
    print("measurement_manifest.json und manifest_table.adoc geschrieben:", len(files), "Dateien")


if __name__ == "__main__":
    main()

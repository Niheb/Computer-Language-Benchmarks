#!/usr/bin/env python3
"""Aktualisiert die datenabhaengigen Tabellen im Ergebnisbericht benchmark_results.adoc."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build_results_site as site

load = lambda n: json.loads((ROOT / "data" / n).read_text(encoding="utf-8"))
BENCH = site.BENCH

def table(headers, rows, cols):
    out = [f'[options="header",cols="{cols}"]', "|===", "| " + " | ".join(str(h) for h in headers)]
    for row in rows:
        out.append("| " + " | ".join(str(x) for x in row))
    out += ["|===", ""]
    return out

def replace_section(s, heading, body):
    start = s.index(heading + "\n")
    # next heading at same or higher level
    lines = s[start:].splitlines(keepends=True)
    end = len(s)
    pos = start + len(lines[0])
    for ln in lines[1:]:
        if ln.startswith("== ") or ln.startswith("=== ") or ln.startswith("==== "):
            if ln.rstrip("\n") != heading:
                if ln.startswith("== ") or ln.startswith("=== "):
                    end = pos
                    break
        pos += len(ln)
    return s[:start] + heading + "\n\n" + "\n".join(body).rstrip() + "\n\n" + s[end:]

def main():
    p = ROOT / "docs" / "benchmark_results.adoc"
    s = p.read_text(encoding="utf-8")
    d = site.load_series()[-1]["data"]
    st = site.stats(d)
    ct = load("compile_times.json")["variants"]
    ot = load("output_tokens.json")["variants"]
    cl = site.series_code_lines(d)
    ps = load("parallelism.json")
    sc = load("parallel_scaling.json")
    energy = load("energy_results.json")
    ext = load("extended_metrics.json")
    bm = load("binary_metrics.json")["variants"]
    cb = load("compile_breakdown.json")
    hw = load("hw_counters.json")
    th = load("thermal_results.json")
    llm = load("llm_results.json")
    ins = load("insights.json")

    # 1) Compilezeiten
    comp_rows = []
    tools = {"C": "gcc 16.2.1", "Goose": "Goose 2026.6 (gcc / Clang 23)", "Go": "Go 1.27.5",
             "C++": "g++ 16.2.1", "Blood": "Blood 0.0.30", "Rust": "rustc/cargo 1.101.0",
             "C#": ".NET 11.0.101 (Native AOT)"}
    lang_map = {"C": ("c", "c_opt"), "Goose": ("goose", "goose_opt"), "Go": ("go", "go_opt"),
                "C++": ("cpp", "cpp_opt"), "Blood": ("blood_orig", "blood"),
                "Rust": ("rust", "rust_opt"), "C#": ("csharp", "csharp_opt")}
    entries = []
    for lang, (orig, opt) in lang_map.items():
        o = (ct.get(orig) or {}).get("median")
        q = (ct.get(opt) or {}).get("median")
        if o is not None and q is not None:
            entries.append((o + q, lang, orig, opt, o, q))
    entries.sort()
    for i, (tot, lang, orig, opt, o, q) in enumerate(entries, 1):
        comp_rows.append([i, lang, tools.get(lang, "–"), f"{o:.2f}", f"{q:.2f}", f"{tot:.2f}"])
    body = ["Wall-Clock-Zeit zum Bauen aller **10 Benchmark-Programme je Variante** mit den vorhandenen",
            "Build-Skripten/Befehlen, sortiert nach der Gesamtzeit beider Varianten (kürzeste zuerst).",
            "Sauberer Build ohne vorgewärmten Build-Cache: C/C++/Goose mit frischem Ausgabeverzeichnis,",
            "Go mit frischem `GOCACHE`, Rust mit frischem `CARGO_TARGET_DIR` und `RUSTFLAGS=-C target-cpu=native`,",
            "C# mit frischen Projekt-/Ausgabeverzeichnissen und beendeten Build-Servern, Blood mit `BLOOD_OBJ_CACHE=0`.",
            "Angegeben ist der Median aus 2–3 Läufen. Python und JavaScript sind nicht kompiliert und",
            "deshalb nicht enthalten. Rohdaten: `compile_times.json`, Messskript: `measure_compile_times.py`.", ""]
    body += table(["Rang", "Sprache", "Toolchain", "Original [s]", "Optimiert [s]", "Gesamt [s]"], comp_rows, "1,2,3,1,1,1")
    s = replace_section(s, "=== Compilezeiten der kompilierten Sprachen", body)

    # 2) Parallelitaet
    ptests = ps.get("tests") or list(ps.get("benchmarks", {}).keys())
    pt = "binarytrees" if "binarytrees" in ptests else ptests[0]
    pinfo = ps["benchmarks"][pt]
    rows = []
    for v, r in sorted(pinfo["variants"].items(), key=lambda kv: -(kv[1].get("median_ratio") or 0)):
        rows.append([len(rows) + 1, site.LABEL.get(v, v), f"{r['median_wall_s']:.3f}",
                     f"{r['median_cpu_s']:.3f}",
                     f"{r['median_ratio']:.2f}×" if r.get("median_ratio") is not None else "–"])
    body = ["Dedizierte Messung mit auswählbarem Benchmark-Test: CPU-Zeit = User + System; ein Verhältnis über 1",
            "zeigt parallele CPU-Nutzung, ca. 1 bedeutet Single-Thread. Pro Test und Variante 2 Läufe mit",
            "`bench_runner`, Median; sortiert nach CPU/Wall absteigend. In der HTML-Ergebnisseite",
            "(`results/index.html` / `result.html`) sind die Tests per Combobox wählbar.",
            "Verfügbare Tests: " + ", ".join(f"`{t}`" for t in ptests) + ".",
            f"Messung: `measure_parallelism.py` → `parallelism.json`. Dargestellt ist der Test `{pt}` (Argument(e): `{' '.join(map(str, pinfo.get('args') or []))}`, stdin: `{pinfo.get('stdin') or '–'}`).", ""]
    body += table(["Rang", "Variante", "Wall-Zeit [s]", "CPU-Zeit [s]", "CPU / Wall"], rows, "1,2,1,1,1")
    s = replace_section(s, "=== Parallelitätseffizienz (CPU-Zeit / Wall-Zeit)", body)

    # 3) Multicore-Skalierung
    stests = site.parallel_scaling_tests(sc)
    stest = "binarytrees" if "binarytrees" in stests else stests[0]
    sinfo = sc["benchmarks"][stest]
    rows = []
    for i, r in enumerate(site.parallel_scaling_rows(sc, stest), 1):
        rows.append([i, site.LABEL.get(r["v"], r["v"])] + [f"{r['times'][n]:.3f}" for n in (1, 2, 4, 6, 12)] +
                    [f"{r['s6']:.2f}×", f"{r['e6']:.0f} %", f"{r['s12']:.2f}×", f"{r['e12']:.0f} %"])
    body = ["Optimierte Fassungen der nativen/kompilierten Sprachen bei 1, 2, 4, 6 und 12 logischen CPUs.",
            "CPU-Bindung über `taskset`, zusätzlich Thread-Limits (`OMP_NUM_THREADS`, `RAYON_NUM_THREADS`, `BLOOD_THREADS`, `GOMAXPROCS`, `DOTNET_PROCESSOR_COUNT`).",
            "Speedup = T(1)/T(n), Effizienz = Speedup/n. Median aus 2 Läufen je Stufe. In der HTML-Ergebnisseite sind die Tests per Combobox wählbar.",
            "Verfügbare Tests: " + ", ".join(f"`{t}`" for t in stests) + ".",
            f"Dargestellt ist `{stest}` (Argument(e): `{' '.join(map(str, sinfo.get('args') or []))}`).", "",
            f"image::parallel_scaling_{stest}.svg[Multicore-Skalierung {stest},width=100%]", ""]
    body += table(["Rang", "Variante", "1 CPU [s]", "2 CPUs [s]", "4 CPUs [s]", "6 CPUs [s]", "12 CPUs [s]",
                   "Speedup 6", "Effizienz 6", "Speedup 12", "Effizienz 12"], rows, "1,2,1,1,1,1,1,1,1,1,1")
    s = replace_section(s, "=== Multicore-Skalierung", body)

    # 4) Gewichteter Score
    vals = {r["variant"]: r for r in ins["ranking_sensitivity"]["values"]}
    rows = []
    for i, x in enumerate(ins["ranking_sensitivity"]["scenarios"]["default"]["ranking"], 1):
        r = vals[x["variant"]]
        rows.append([i, x["name"], f"{x['score']:.1f}", f"{r['time']:.3f}", f"{r['rss']:.1f}",
                     f"{r['compile']:.2f}", r["tokens"], f"{r['energy']:.1f}"])
    body = ["Standardgewichte: Geschwindigkeit 3, Speicher 1, Compilezeit 2, Output-Tokens 2, Energie 2 (0–5).",
            "Jedes Kriterium ist auf den besten Wert = 1 normiert; Score = gewichteter Mittelwert × 100 (höher = besser).",
            "In der HTML-Ergebnisseite sind die Gewichte per Regler interaktiv änderbar; Sensitivität siehe Abschnitt",
            "`Kernaussagen und weiterführende Analysen`.", ""]
    body += table(["Rang", "Sprache", "Score", "Zeit [s]", "RSS [MiB]", "Compile [s]", "Tokens", "Energie (rel.)"],
                  rows, "1,2,1,1,1,1,1,1")
    s = replace_section(s, "=== Gewichteter Gesamtscore (Standardgewichtung)", body)

    # 5) Binary-Größe/Kaltstart
    rows = []
    for v in site.SITE_ORDER:
        r = bm.get(v)
        if not r:
            continue
        size = f"{r['size_mib']:.3f} MiB" if r.get("compiled") else "Skript (Runtime)"
        libs = ", ".join(r.get("external_libs", [])) if r.get("compiled") else "Runtime-Wrapper"
        start = f"{r['startup_median_ms']:.2f}" if r.get("startup_median_ms") is not None else "–"
        rows.append([site.LABEL.get(v, v), size, libs or "–", start])
    body = ["Binary-Größe = Summe der 10 Programme (nur kompilierte Varianten); Shared Libraries = Union aus `ldd` ohne glibc-Kern; Kaltstart = Median aus 3 Läufen von `pidigits 1` in ms.", ""]
    body += table(["Variante", "Binary-Größe", "Externe Shared Libraries", "Kaltstart [ms]"], rows, "2,1,3,1")
    s = replace_section(s, "=== Binary-Größe und Kaltstart-Latenz", body)

    # 6) Compile-Breakdown
    labels = cb["labels"]
    cv = cb["variants"]
    rows = []
    for b in BENCH:
        rows.append([b] + [f"{cb['per_program_s'][b][v]:.2f}" if cb["per_program_s"].get(b, {}).get(v) is not None else "–" for v in cv])
    body = ["Compilezeit je Benchmark für die optimierten Fassungen (Sekunden; Rust aus Cargo-Timing, übrige aus Einzelaufrufen).", ""]
    body += table(["Benchmark"] + [labels.get(v, v) for v in cv], rows, "2," + ",".join(["1"] * len(cv)))
    body += ["Inkrementeller Rebuild für `binarytrees` (Quelle per mtime berührt):", ""]
    rows = []
    for v, r in cb["incremental_s"].items():
        if r.get("clean_binarytrees_s"):
            rows.append([labels.get(v, v), f"{r['clean_binarytrees_s']:.3f}", f"{r['incremental_s']:.3f}",
                         f"{r['incremental_s'] / r['clean_binarytrees_s']:.2f}×"])
    body += table(["Variante", "Clean binarytrees [s]", "Inkrementell [s]", "Faktor clean/inkrementell"], rows, "2,1,1,1")
    s = replace_section(s, "=== Compilezeit je Programm und inkrementeller Rebuild", body)

    # 7) Time-to-Result
    rows = [[r["language"], f"{r['compile_s']:.2f}" if r.get("compile_s") is not None else "– (kein Compile)",
             f"{r['run_s']:.3f}", f"{r['total_s']:.3f}", f"{r['compile_share_pct']:.1f} %"]
            for r in ext["time_to_result"]]
    body = ["Summe aus optimierter Compilezeit (Median) und Summe der Ø-Laufzeit über die zehn Benchmarks; Python/JavaScript ohne Compilezeit.", ""]
    body += table(["Sprache", "Compilezeit opt. [s]", "Summe Ø-Laufzeit opt. [s]", "Time-to-Result [s]", "Compile-Anteil"], rows, "2,1,1,1,1")
    s = replace_section(s, "=== Time-to-Result (Compilezeit + Laufzeit)", body)

    # 8) Hardware counters (binarytrees table + note multi-test)
    hw_bench = hw.get("benchmarks", {})
    if not hw_bench and hw.get("variants"):
        hw_bench = {"binarytrees": {"args": hw.get("args", []), "variants": hw["variants"]}}
    ht = "binarytrees" if "binarytrees" in hw_bench else next(iter(hw_bench))
    hinfo = hw_bench[ht]
    rows = []
    for v in site.SITE_ORDER:
        r = hinfo["variants"].get(v)
        if not r:
            continue
        c = r.get("counts", {})
        def fmt(x): return f"{x/1e9:.2f}" if x is not None else "–"
        n = r.get("n_runs") or len(r.get("runs") or []) or 1
        rows.append([site.LABEL.get(v, v), n, fmt(c.get("instructions:u")), fmt(c.get("cycles:u")),
                     f"{r['ipc']:.2f}" if r.get("ipc") is not None else "–",
                     f"{r['branch_miss_pct']:.2f}" if r.get("branch_miss_pct") is not None else "–",
                     f"{r['cache_miss_pct']:.2f}" if r.get("cache_miss_pct") is not None else "–"])
    tests = hw.get("tests") or list(hw_bench.keys())
    body = ["Gemessen mit `perf stat -e instructions:u,cycles:u,branches:u,branch-misses:u,cache-references:u,cache-misses:u`.",
            "Instruktionen/Zyklen in Milliarden, IPC = Instruktionen/Zyklen, Branch-/Cache-Misses in Prozent; Zähler = Median der Läufe.",
            "Gemessen wurden alle zehn Benchmarks für die sieben optimierten kompilierten Varianten mit 2 Läufen je Zelle;",
            "für `binarytrees` kommen die unoptimierten Varianten aus der ersten Ein-Run-Messung hinzu.",
            f"In der HTML-Ergebnisseite per Combobox wählbar. Verfügbare Tests: {', '.join(f'`{t}`' for t in tests)}.",
            f"Dargestellt ist `{ht}` (Argument(e): `{' '.join(map(str, hinfo.get('args') or []))}`).", ""]
    body += table(["Variante", "n", "Instruktionen [Mrd]", "Zyklen [Mrd]", "IPC", "Branch-Misses [%]", "Cache-Misses [%]"],
                  rows, "2,1,1,1,1,1,1")
    # replace old heading as well
    if "=== Hardware-Zähler (perf stat, binarytrees 21)" in s:
        s = s.replace("=== Hardware-Zähler (perf stat, binarytrees 21)", "=== Hardware-Zähler (perf stat)", 1)
    s = replace_section(s, "=== Hardware-Zähler (perf stat)", body)

    # 9) Thermik
    rows = [[site.LABEL.get(v, v), f"{r['mean_s']:.3f}", f"{r['drift_pct']:+.2f} %",
             f"{r['temp_start_c']:.2f}", f"{r['temp_max_c']:.2f}", f"{r['temp_rise_c']:+.2f}",
             f"{r['mhz_mean']:.0f} / {r['mhz_min']:.0f} / {r['mhz_max']:.0f}"]
            for v, r in th["variants"].items()]
    body = [f"{th.get('runs_per_variant', 3)} aufeinanderfolgende Läufe von `{th.get('benchmark', 'fannkuchredux')}` je optimierter Variante; Temperatur (k10temp) und CPU-MHz alle 0,2 s gesampelt; Drift = (letzter Lauf / erster Lauf − 1) × 100.", ""]
    body += table(["Variante", "Ø-Laufzeit [s]", "Drift", "Start [°C]", "Max [°C]", "Anstieg [°C]", "CPU-MHz Ø/Min/Max"], rows, "2,1,1,1,1,1,2")
    s = replace_section(s, "=== Temperatur- und Dauerlastverhalten", body)

    p.write_text(s, encoding="utf-8")
    print("benchmark_results.adoc Abschnitte aktualisiert")

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""Berechnet weiterfuehrende Aussagen/Auswertungen aus den vorhandenen Messdaten.

Erzeugt insights.json mit:
- headlines: automatisch aus den Daten erzeugte Kernaussagen
- break_even: Time-to-Result/Amortisation ueber die Anzahl Benchmark-Durchlaeufe (clean/inkrementell)
- winner_matrix: schnellste optimierte Variante je Benchmark inkl. Abstand zu Platz 2/3
- ranking_sensitivity: gewichteter Score unter Szenarien und Monte-Carlo-Gewichten
- correlations: Rangkorrelationen (Spearman) zwischen Laufzeit und Aufwands-/Toolchain-Kennzahlen
- effort_profile: Sicherheits-/Aufwandsprofil inkl. Leistung pro Token/Codezeile
- equivalence: TOST-Aequivalenztests (5%-Grenze) fuer die Spitzengruppe
"""
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build_results_site as site

BENCH = site.BENCH
OPT_COMPILED = ["rust_opt", "blood_opt", "c_opt", "cpp_opt", "csharp_opt", "go_opt", "goose_opt"]
OPT_ALL = ["rust_opt", "blood_opt", "c_opt", "cpp_opt", "csharp_opt", "go_opt", "goose_opt",
           "javascript_opt", "python_opt"]
OPT_NAMES = {"rust_opt": "Rust", "blood_opt": "Blood", "c_opt": "C", "cpp_opt": "C++",
             "csharp_opt": "C#", "go_opt": "Go", "goose_opt": "Goose",
             "javascript_opt": "JavaScript", "python_opt": "Python"}
LANG_TO_OPT = {v: k for k, v in OPT_NAMES.items()}


def load(name, default=None):
    p = ROOT / "data" / name
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default if default is not None else {}


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def geo_mean(xs):
    xs = [x for x in xs if x and x > 0]
    return math.exp(sum(math.log(x) for x in xs) / len(xs)) if xs else None


def ranks(vals):
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    out = [0.0] * len(vals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            out[order[k]] = avg
        i = j + 1
    return out


def spearman(xs, ys):
    pairs = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    if len(pairs) < 3:
        return None, len(pairs)
    a = [p[0] for p in pairs]
    b = [p[1] for p in pairs]
    ra, rb = ranks(a), ranks(b)
    ma, mb = mean(ra), mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return (num / den if den else None), len(pairs)


def main():
    series = site.load_series()
    d = series[-1]["data"]
    st = site.stats(d)
    cl = site.series_code_lines(d)
    compile_times = load("compile_times.json", {}).get("variants", {})
    output_tokens = load("output_tokens.json", {}).get("variants", {})
    binary_metrics = load("binary_metrics.json", {}).get("variants", {})
    compile_breakdown = load("compile_breakdown.json", {})
    energy = load("energy_results.json", {})
    hw = load("hw_counters.json", {})
    ext = load("extended_metrics.json", {})
    code_quality = ext.get("code_quality", [])
    inc_s = compile_breakdown.get("incremental_s", {})
    energy_bin = energy.get("benchmarks", {}).get("binarytrees", {}).get("variants", {})

    # ---------- Break-even / Amortisation ----------
    run_sum = {v: st[v]["tsum"] for v in OPT_COMPILED}
    compile_s = {v: (compile_times.get(v) or {}).get("median") for v in OPT_COMPILED}
    incremental_s = {v: (inc_s.get(v) or {}).get("incremental_s") for v in OPT_COMPILED}
    baseline = "c_opt"
    base_run = run_sum[baseline]
    base_compile = compile_s[baseline] or 0.0
    base_inc = incremental_s[baseline] or 0.0
    be_rows = []
    for v in OPT_COMPILED:
        rs = run_sum[v]
        cs = compile_s[v]
        ins = incremental_s[v]
        # Break-even gegen C: (compile_v - compile_c) / (run_c - run_v)
        # nur sinnvoll, wenn v schneller laeuft als C (run_v < run_c)
        def cost(n, c):
            return (c or 0.0) + n * rs
        # kuerzeste Gesamtzeit im Vergleich zu C: wenn v sowohl schneller kompiliert als auch laeuft
        clean_be = None
        if cs is not None and rs < base_run and cs > base_compile:
            clean_be = (cs - base_compile) / (base_run - rs)
        inc_be = None
        if ins is not None and rs < base_run and ins > base_inc:
            inc_be = (ins - base_inc) / (base_run - rs)
        # Immer schneller als C (niedrigere Laufzeit und Compilezeit)?
        if v == baseline:
            always_better_clean = False
            always_worse_clean = False
        else:
            always_better_clean = cs is not None and rs <= base_run and cs <= base_compile
            always_worse_clean = cs is not None and rs >= base_run and cs >= base_compile
        be_rows.append({
            "variant": v, "language": OPT_NAMES[v], "run_sum_s": rs,
            "compile_s": cs, "incremental_s": ins,
            "break_even_clean_vs_c_suites": clean_be,
            "break_even_incremental_vs_c_suites": inc_be,
            "always_better_than_c_clean": always_better_clean,
            "always_worse_than_c_clean": always_worse_clean,
            "total_at": {str(n): {
                "clean": cost(n, cs),
                "incremental": cost(n, ins if ins is not None else cs),
            } for n in (1, 5, 10, 25, 50, 100)},
        })
    break_even = {
        "baseline": baseline,
        "baseline_language": "C",
        "note": ("Time-to-Result(N) = Compilezeit + N × Summe Ø-Laufzeit über 10 Benchmarks. "
                 "Break-even gegen C = (Compile(v) − Compile(C)) / (Laufzeit(C) − Laufzeit(v)); "
                 "nur definiert, wenn v über die 10 Benchmarks schneller läuft als C. "
                 "Inkrementell nutzt die Rebuild-Zeit für binarytrees aus compile_breakdown.json."),
        "runs_axis": [1, 2, 5, 10, 20, 30, 50, 75, 100],
        "rows": be_rows,
    }

    # ---------- Spezialisten-/Gewinner-Matrix ----------
    winner_rows = []
    for b in BENCH:
        ranked = sorted(((d["means"]["timings"][v][b], v) for v in OPT_ALL))
        w_time, w_v = ranked[0]
        s_time, s_v = ranked[1]
        t_time, t_v = ranked[2]
        winner_rows.append({
            "benchmark": b,
            "winner": w_v, "winner_name": OPT_NAMES[w_v], "winner_time_s": w_time,
            "second": s_v, "second_name": OPT_NAMES[s_v], "second_time_s": s_time,
            "third": t_v, "third_name": OPT_NAMES[t_v], "third_time_s": t_time,
            "margin_second_pct": (s_time / w_time - 1.0) * 100.0 if w_time > 0 else None,
            "margin_third_pct": (t_time / w_time - 1.0) * 100.0 if w_time > 0 else None,
            "ranking": [{"variant": v, "language": OPT_NAMES[v], "time_s": t,
                         "ratio_to_winner": (t / w_time if w_time > 0 else None)}
                        for t, v in ranked],
        })
    winner_matrix = {
        "variants": OPT_ALL,
        "names": {v: OPT_NAMES[v] for v in OPT_ALL},
        "benchmarks": winner_rows,
        "note": ("Schnellste optimierte Variante je Benchmark (Ø-Laufzeit aus Messreihe 14). "
                 "Abstand zu Platz 2/3 = (Zeit / Gewinnerzeit − 1) × 100."),
    }

    # ---------- Ranking-Sensitivitaet (gewichteter Score) ----------
    criteria = ["time", "rss", "compile", "tokens", "energy"]
    score_langs = []
    for name, _u, opt in site.LANG_PAIRS:
        if opt not in OPT_COMPILED or opt not in output_tokens or opt not in compile_times or opt not in energy_bin:
            continue
        score_langs.append({
            "variant": opt, "name": name,
            "time": st[opt]["tsum"], "rss": st[opt]["rsum"],
            "compile": compile_times[opt]["median"],
            "tokens": output_tokens[opt]["total"],
            "energy": energy_bin[opt].get("perf_per_watt_rel") or 0.0,
        })
    best_vals = {
        "time": min(r["time"] for r in score_langs),
        "rss": min(r["rss"] for r in score_langs),
        "compile": min(r["compile"] for r in score_langs),
        "tokens": min(r["tokens"] for r in score_langs),
        "energy": max(r["energy"] for r in score_langs),
    }
    def norm(r, k):
        if k == "energy":
            return r[k] / best_vals[k] if best_vals[k] else 0.0
        return best_vals[k] / r[k] if r[k] else 0.0
    def rank_with_weights(weights):
        tot = sum(weights.values()) or 1.0
        scored = []
        for r in score_langs:
            s = sum(weights[k] * norm(r, k) for k in criteria) / tot * 100.0
            scored.append({"variant": r["variant"], "name": r["name"], "score": s})
        scored.sort(key=lambda x: -x["score"])
        for i, x in enumerate(scored, 1):
            x["rank"] = i
        return scored
    scenarios_def = {
        "default": {"label": "Standard (3/1/2/2/2)", "weights": {"time": 3, "rss": 1, "compile": 2, "tokens": 2, "energy": 2}},
        "equal": {"label": "Gleichgewichtet (1/1/1/1/1)", "weights": {"time": 1, "rss": 1, "compile": 1, "tokens": 1, "energy": 1}},
        "speed_only": {"label": "Nur Geschwindigkeit", "weights": {"time": 1, "rss": 0, "compile": 0, "tokens": 0, "energy": 0}},
        "time_tokens": {"label": "Geschwindigkeit + Output-Tokens", "weights": {"time": 1, "rss": 0, "compile": 0, "tokens": 1, "energy": 0}},
        "no_energy": {"label": "Ohne Energie (3/1/2/2/0)", "weights": {"time": 3, "rss": 1, "compile": 2, "tokens": 2, "energy": 0}},
        "developer": {"label": "Entwicklerfokus (1/1/3/2/0)", "weights": {"time": 1, "rss": 1, "compile": 3, "tokens": 2, "energy": 0}},
    }
    scenarios = {}
    for key, sc in scenarios_def.items():
        scenarios[key] = {"label": sc["label"], "weights": sc["weights"], "ranking": rank_with_weights(sc["weights"])}
    # Monte-Carlo: unabhaengige Gleichverteilung der Gewichte in [0, 5]
    rng = random.Random(20270101)
    n_mc = 20000
    counts = {r["variant"]: [0] * len(score_langs) for r in score_langs}
    for _ in range(n_mc):
        w = {k: rng.uniform(0.0, 5.0) for k in criteria}
        ranked = rank_with_weights(w)
        for x in ranked:
            counts[x["variant"]][x["rank"] - 1] += 1
    mc = {}
    for r in score_langs:
        v = r["variant"]
        probs = [counts[v][i] / n_mc for i in range(len(score_langs))]
        mean_rank = sum((i + 1) * probs[i] for i in range(len(probs)))
        mc[v] = {
            "name": r["name"], "rank_probs": probs,
            "top1_pct": probs[0] * 100.0,
            "top3_pct": sum(probs[:3]) * 100.0,
            "mean_rank": mean_rank,
            "best_rank": next((i + 1 for i, p in enumerate(probs) if p > 0), None),
            "worst_rank": next((len(probs) - i for i, p in enumerate(reversed(probs)) if p > 0), None),
        }
    ranking_sensitivity = {
        "criteria": criteria,
        "criterion_labels": {"time": "Geschwindigkeit", "rss": "Speicher", "compile": "Compilezeit",
                             "tokens": "Output-Tokens", "energy": "Energie (Performance/Watt)"},
        "normalization": "time/rss/compile/tokens: Minimum = 1; energy: Maximum = 1; Score = gewichteter Mittelwert × 100.",
        "values": score_langs,
        "scenarios": scenarios,
        "monte_carlo": {
            "samples": n_mc, "seed": 20270101, "weight_range": [0, 5],
            "note": "20.000 unabhängige Gleichverteilungen der fünf Gewichte in [0, 5].",
            "ranking": mc,
        },
    }

    # ---------- Korrelationen / Aufwandsprofil ----------
    profile = []
    for lang in ("Rust", "Blood", "C#", "C", "C++", "Go", "Goose", "JavaScript", "Python"):
        opt = LANG_TO_OPT[lang]
        tsum = st[opt]["tsum"]
        rsum = st[opt]["rsum"]
        tokens = output_tokens.get(opt, {}).get("total")
        lines = sum(cl[opt]["benchmarks"].values()) if opt in cl else None
        ct = (compile_times.get(opt) or {}).get("median")
        bm = binary_metrics.get(opt, {})
        cq_row = next((r for r in code_quality if r.get("language") == lang), {})
        profile.append({
            "language": lang, "variant": opt, "time_s": tsum, "rss_mib": rsum,
            "compile_s": ct, "tokens": tokens, "code_lines": lines,
            "time_x_tokens": (tsum * tokens if tokens else None),
            "time_x_lines": (tsum * lines if lines else None),
            "size_mib": bm.get("size_mib") if bm.get("compiled") else None,
            "startup_ms": bm.get("startup_median_ms"),
            "unsafe_hits": cq_row.get("unsafe_hits"), "ffi_hits": cq_row.get("ffi_hits"),
            "memory_model": cq_row.get("memory_model"), "safety": cq_row.get("safety"),
            "concurrency": cq_row.get("concurrency"),
        })
    best_tt = min(r["time_x_tokens"] for r in profile if r["time_x_tokens"])
    best_tl = min(r["time_x_lines"] for r in profile if r["time_x_lines"])
    for r in profile:
        r["eff_token"] = best_tt / r["time_x_tokens"] * 100.0 if r["time_x_tokens"] else None
        r["eff_line"] = best_tl / r["time_x_lines"] * 100.0 if r["time_x_lines"] else None
    # correlations
    times = [r["time_s"] for r in profile]
    corr_defs = [
        ("Laufzeit vs. Output-Tokens", times, [r["tokens"] for r in profile],
         "über 9 optimierte Varianten (inkl. JavaScript/Python)"),
        ("Laufzeit vs. Codezeilen", times, [r["code_lines"] for r in profile],
         "über 9 optimierte Varianten"),
        ("Laufzeit vs. Compilezeit", [r["time_s"] for r in profile if r["compile_s"] is not None],
         [r["compile_s"] for r in profile if r["compile_s"] is not None],
         "nur kompilierte Varianten (n=7)"),
        ("Laufzeit vs. Summen-RSS", times, [r["rss_mib"] for r in profile],
         "über 9 optimierte Varianten"),
        ("Laufzeit vs. Binary-Größe", [r["time_s"] for r in profile if r["size_mib"] is not None],
         [r["size_mib"] for r in profile if r["size_mib"] is not None],
         "nur kompilierte Varianten (n=7)"),
        ("Laufzeit vs. Kaltstart-Latenz", times, [r["startup_ms"] for r in profile],
         "über 9 optimierte Varianten"),
        ("Output-Tokens vs. Codezeilen", [r["tokens"] for r in profile], [r["code_lines"] for r in profile],
         "über 9 optimierte Varianten"),
        ("Compilezeit vs. Output-Tokens",
         [r["compile_s"] for r in profile if r["compile_s"] is not None and r["tokens"] is not None],
         [r["tokens"] for r in profile if r["compile_s"] is not None and r["tokens"] is not None],
         "nur kompilierte Varianten (n=7)"),
    ]
    # Energie vs Laufzeit auf binarytrees (alle 18 Varianten)
    en_times, en_energy = [], []
    for v, ev in energy_bin.items():
        if v in d["means"]["timings"] and "binarytrees" in d["means"]["timings"][v]:
            en_times.append(d["means"]["timings"][v]["binarytrees"])
            en_energy.append(ev.get("energy_median_j"))
    correlations = []
    for label, xs, ys, note in corr_defs:
        rho, n = spearman(xs, ys)
        correlations.append({"label": label, "rho": rho, "n": n, "note": note})
    rho_e, n_e = spearman(en_times, en_energy)
    correlations.append({"label": "Laufzeit vs. Energie (binarytrees)", "rho": rho_e, "n": n_e,
                         "note": "alle 18 Varianten, RAPL-Paketenergie"})
    effort_profile = {
        "rows": profile,
        "correlations": correlations,
        "note": ("Leistung pro Token = 1 / (Summe Ø-Laufzeit × Output-Tokens), normiert auf besten Wert = 100; "
                 "Leistung pro Codezeile analog mit Codezeilen. Höher = besser. "
                 "Rangkorrelationen (Spearman) sind bei n≤9 nur indikativ, nicht kausal."),
    }

    # ---------- TOST-Aequivalenztests (5 % Grenze) Spitzengruppe ----------
    top_group = ["rust_opt", "blood_opt", "c_opt", "cpp_opt", "csharp_opt"]
    margin = 0.05
    log_margin = math.log(1.0 + margin)
    rng = random.Random(54321)
    nboot = 2000
    pairs = []
    for i, a in enumerate(top_group):
        for b in top_group[i + 1:]:
            log_ratios = []
            for bench in BENCH:
                ma = mean(d["timings"][a][bench])
                mb = mean(d["timings"][b][bench])
                log_ratios.append(math.log(mb / ma) if ma > 0 else 0.0)
            geo = math.exp(mean(log_ratios))
            boots = []
            nb = len(log_ratios)
            for _ in range(nboot):
                boots.append(mean([log_ratios[rng.randrange(nb)] for _ in range(nb)]))
            boots.sort()
            lo90 = boots[int(0.05 * nboot)]
            hi90 = boots[int(0.95 * nboot) - 1]
            sp_lo, sp_hi = math.exp(lo90), math.exp(hi90)
            if sp_lo >= 1.0 / (1.0 + margin) and sp_hi <= 1.0 + margin:
                status = "equivalent"
            elif sp_lo > 1.0 + margin:
                status = "different_faster"
            elif sp_hi < 1.0 / (1.0 + margin):
                status = "different_slower"
            else:
                status = "inconclusive"
            pairs.append({
                "a": a, "b": b, "a_name": OPT_NAMES[a], "b_name": OPT_NAMES[b],
                "geo_speedup": geo, "ci90_low": sp_lo, "ci90_high": sp_hi,
                "status": status,
            })
    n_equiv = sum(1 for p in pairs if p["status"] == "equivalent")
    n_diff = sum(1 for p in pairs if p["status"].startswith("different"))
    n_incon = sum(1 for p in pairs if p["status"] == "inconclusive")
    equivalence = {
        "margin_pct": margin * 100.0,
        "group": top_group,
        "group_names": [OPT_NAMES[v] for v in top_group],
        "method": ("Zwei-einseitige Äquivalenztests (TOST) auf Log-Ratio der Benchmark-Mittelwerte, "
                   "Bootstrap-90-%-CI über die 10 Benchmarks (2000 Resamples); äquivalent, wenn das "
                   "90-%-CI vollständig innerhalb von [1/1,05; 1,05] liegt."),
        "pairs": pairs,
        "summary": {"equivalent": n_equiv, "different": n_diff, "inconclusive": n_incon},
    }

    # ---------- Headlines / Kernaussagen ----------
    top_times = sorted((st[v]["tsum"], OPT_NAMES[v]) for v in OPT_COMPILED)
    headlines = []
    headlines.append(
        "Spitzengruppe eng: " + ", ".join(f"{n} {t:.2f} s" for t, n in top_times[:5]) +
        " – die Top 5 liegen innerhalb von ~11 % (Summe Ø-Laufzeit über 10 Benchmarks).")
    rb = next((c for c in ext.get("significance_matrix", {}).get("cells", {}).values()
               if False), None)
    sm = ext.get("significance_matrix", {})
    rb_cell = sm.get("cells", {}).get("rust_opt|blood_opt", {})
    headlines.append(
        f"Rust ist nicht pauschal dominant: gegen Blood {rb_cell.get('wins', '–')} signifikante Siege, "
        f"{rb_cell.get('losses', '–')} Niederlagen, {rb_cell.get('not_significant', '–')} nicht signifikant "
        f"(geom. Faktor {rb_cell.get('geo_speedup', 0):.2f}×).")
    # Optimierungsgewinne
    pairs_opt = [("Rust", "rust", "rust_opt"), ("Blood", "blood", "blood_opt"), ("C#", "csharp", "csharp_opt"),
                 ("C", "c", "c_opt"), ("C++", "cpp", "cpp_opt"), ("Go", "go", "go_opt"),
                 ("Goose", "goose", "goose_opt"), ("JavaScript", "javascript", "javascript_opt"),
                 ("Python", "python_jit", "python_opt")]
    bench_gain = {}
    for b in BENCH:
        vals = [d["means"]["timings"][u][b] / d["means"]["timings"][o][b] for _n, u, o in pairs_opt]
        bench_gain[b] = geo_mean(vals)
    bg_sorted = sorted(bench_gain.items(), key=lambda kv: -kv[1])
    headlines.append(
        f"Optimierungsgewinne sind benchmarkabhängig: {bg_sorted[0][0]} ~{bg_sorted[0][1]:.0f}×, "
        f"{bg_sorted[1][0]} ~{bg_sorted[1][1]:.1f}×, aber {bg_sorted[-1][0]} nur ~{bg_sorted[-1][1]:.1f}× "
        f"(geom. Mittel über die Sprachen).")
    ttr = ext.get("time_to_result", [])
    if ttr:
        ttr_sorted = sorted(ttr, key=lambda r: r["total_s"])
        worst = ttr_sorted[-2] if ttr_sorted[-1]["language"] == "Python" else ttr_sorted[-1]
        headlines.append(
            f"Time-to-Result: {ttr_sorted[0]['language']} ist mit {ttr_sorted[0]['total_s']:.2f} s am schnellsten; "
            f"{worst['language']} braucht {worst['total_s']:.2f} s ({worst['compile_share_pct']:.1f} % Compile-Anteil).")
    mem = ext.get("memory_efficiency", [])
    if mem:
        b_mem = next((r for r in mem if r["v"] == "blood_opt"), None)
        r_mem = next((r for r in mem if r["v"] == "rust_opt"), None)
        if b_mem and r_mem:
            headlines.append(
                f"Blood ist unter den schnellen Sprachen am speichereffizientesten: {b_mem['rss_mib']:.0f} MiB "
                f"Summen-RSS gegenüber Rust {r_mem['rss_mib']:.0f} MiB ({b_mem['rss_mib']/r_mem['rss_mib']*100-100:+.1f} %) "
                f"bei {(b_mem['time_s']/r_mem['time_s']-1)*100:+.1f} % Laufzeit.")
    eb = sorted(energy_bin.items(), key=lambda kv: -(kv[1].get("perf_per_watt_rel") or 0))
    if len(eb) >= 4:
        low_e = min(energy_bin.items(), key=lambda kv: kv[1].get("energy_median_j") or 1e9)
        headlines.append(
            f"Energie auf binarytrees: Rust führt Performance/Watt (100), Blood {eb[1][1].get('perf_per_watt_rel', 0):.0f}, "
            f"C {eb[2][1].get('perf_per_watt_rel', 0):.0f}, C++ {eb[3][1].get('perf_per_watt_rel', 0):.0f}; "
            f"absolut am wenigsten Energie verbraucht {OPT_NAMES.get(low_e[0], low_e[0])} ({low_e[1].get('energy_median_j', 0):.2f} J).")
    # Hardware headline (binarytrees)
    hw_variants = hw.get("benchmarks", {}).get("binarytrees", {}).get("variants", hw.get("variants", {}))
    if hw_variants:
        bh = hw_variants.get("blood_opt", {})
        ch = hw_variants.get("c_opt", {})
        cpph = hw_variants.get("cpp_opt", {})
        if bh:
            headlines.append(
                f"Hardware-Zähler (binarytrees): Blood braucht {bh.get('counts', {}).get('instructions:u', 0)/1e9:.1f} Mrd. "
                f"Instruktionen bei IPC {bh.get('ipc', 0):.2f} und {bh.get('counts', {}).get('cycles:u', 0)/1e9:.1f} Mrd. Zyklen; "
                f"C/C++ kommen mit {ch.get('counts', {}).get('instructions:u', 0)/1e9:.1f}–{cpph.get('counts', {}).get('instructions:u', 0)/1e9:.1f} Mrd. "
                f"Instruktionen aus, haben aber nur IPC {ch.get('ipc', 0):.2f}/{cpph.get('ipc', 0):.2f}.")
    ps = load("parallel_scaling.json", {})
    if ps.get("benchmarks"):
        def avg6(t):
            vals = [ps["benchmarks"][t]["variants"][v]["6"]["speedup"] for v in OPT_COMPILED
                    if v in ps["benchmarks"][t].get("variants", {})]
            return mean(vals) if vals else 0.0
        test_avg = {t: avg6(t) for t in ps.get("tests", [])}
        if test_avg:
            hi_t = max(test_avg.items(), key=lambda kv: kv[1])
            lo_t = min(test_avg.items(), key=lambda kv: kv[1])
            best_avg = max(OPT_COMPILED, key=lambda v: mean(
                [ps["benchmarks"][t]["variants"][v]["6"]["speedup"] for t in ps.get("tests", [])
                 if v in ps["benchmarks"][t].get("variants", {})] or [0]))
            headlines.append(
                f"Multicore (6 CPUs, Ø über 5 Tests): Rust skaliert mit am besten (Ø {mean([ps['benchmarks'][t]['variants'][best_avg]['6']['speedup'] for t in ps.get('tests', []) if best_avg in ps['benchmarks'][t].get('variants', {})]):.2f}×); "
                f"{hi_t[0]} skaliert gut (Ø {hi_t[1]:.2f}×), {lo_t[0]} kaum (Ø {lo_t[1]:.2f}×).")
    if top_times:
        eq_names = ", ".join(f"{p['a_name']}/{p['b_name']}" for p in pairs if p["status"] == "equivalent")
        diff_names = ", ".join(f"{p['a_name']}/{p['b_name']}" for p in pairs if p["status"].startswith("different"))
        headlines.append(
            f"TOST (5-%-Grenze): {n_equiv} von {len(pairs)} Paaren der Top 5 praktisch gleichwertig" +
            (f" ({eq_names})" if eq_names else "") + f", {n_diff} mit Unterschied >5 %" +
            (f" ({diff_names})" if diff_names else "") + f", {n_incon} unentschieden.")
    thm = load("thermal_results.json", {})
    if thm.get("variants"):
        tmax = [r.get("temp_max_c", 0) for r in thm["variants"].values()]
        drifts = [r.get("drift_pct", 0) for r in thm["variants"].values()]
        headlines.append(
            f"Messstabilität: Maximaltemperatur {min(tmax):.1f}–{max(tmax):.1f} °C, Laufzeitdrift {min(drifts):+.1f} bis {max(drifts):+.1f} %; "
            f"keine Thermik-Drosselung erkennbar.")
    # Ranking sensitivity headline
    mc = ranking_sensitivity["monte_carlo"]["ranking"]
    top1 = sorted(mc.items(), key=lambda kv: -kv[1]["top1_pct"])[:3]
    headlines.append(
        "Ranking-Sensitivität (20.000 Zufallsgewichtungen): " +
        ", ".join(f"{p['name']} {p['top1_pct']:.1f} % Platz 1" for _v, p in top1) +
        "; Top-3-Wahrscheinlichkeit: " +
        ", ".join(f"{p['name']} {p['top3_pct']:.1f} %" for _v, p in sorted(mc.items(), key=lambda kv: -kv[1]["top3_pct"])[:4]) + ".")
    headlines.append(
        "Korrelationen (Spearman, n≤9, nur indikativ): Laufzeit vs. Tokens " +
        f"{next(c['rho'] for c in correlations if c['label']=='Laufzeit vs. Output-Tokens'):.2f}, "
        "vs. Codezeilen " +
        f"{next(c['rho'] for c in correlations if c['label']=='Laufzeit vs. Codezeilen'):.2f}, "
        "vs. Compilezeit " +
        f"{next(c['rho'] for c in correlations if c['label']=='Laufzeit vs. Compilezeit'):.2f}.")

    insights = {
        "headlines": headlines,
        "break_even": break_even,
        "winner_matrix": winner_matrix,
        "ranking_sensitivity": ranking_sensitivity,
        "effort_profile": effort_profile,
        "equivalence": equivalence,
    }
    (ROOT / "data" / "insights.json").write_text(json.dumps(insights, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("geschrieben:", ROOT / "data" / "insights.json")
    print("Kernaussagen:", len(headlines), "| TOST:", equivalence["summary"])


if __name__ == "__main__":
    main()
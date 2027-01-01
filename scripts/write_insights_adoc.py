#!/usr/bin/env python3
"""Schreibt insights_section.adoc (Kernaussagen + weiterfuehrende Analysen) aus insights.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ins = json.loads((ROOT / "data" / "insights.json").read_text(encoding="utf-8"))
lines = ["== Kernaussagen und weiterführende Analysen", ""]

hl = ins.get("headlines", [])
if hl:
    lines += ["=== Kernaussagen auf einen Blick", ""]
    lines += [f"* {h}" for h in hl]
    lines += ["", "Automatisch aus den Messdaten erzeugt mit `compute_insights.py` → `insights.json`.", ""]

def table(headers, rows, cols):
    out = [f'[options="header",cols="{cols}"]', "|===", "| " + " | ".join(str(h) for h in headers)]
    for row in rows:
        out.append("| " + " | ".join(str(x) for x in row))
    out += ["|===", ""]
    return out

be = ins.get("break_even", {})
if be.get("rows"):
    lines += ["=== Break-even / Amortisation: Time-to-Result über N Durchläufe", "", be.get("note", ""), ""]
    rows = []
    base_run = next((r["run_sum_s"] for r in be["rows"] if r["variant"] == be.get("baseline")), None)
    for r in be["rows"]:
        if r["variant"] == be.get("baseline"):
            clean = inc = "Baseline"
        else:
            clean = f"{r['break_even_clean_vs_c_suites']:.1f} Durchläufe" if r.get("break_even_clean_vs_c_suites") is not None else "nie"
            inc = f"{r['break_even_incremental_vs_c_suites']:.1f} Durchläufe" if r.get("break_even_incremental_vs_c_suites") is not None else "nie"
            slower = base_run is not None and r["run_sum_s"] >= base_run
            if r.get("break_even_clean_vs_c_suites") is None and slower:
                clean = "nie (C dominiert)" if r.get("always_worse_than_c_clean") else "nie (langsamer als C)"
            if r.get("break_even_incremental_vs_c_suites") is None and slower:
                inc = "nie (langsamer als C)"
        ins_s = f"{r['incremental_s']:.2f}" if r.get("incremental_s") is not None else "–"
        rows.append([r["language"], f"{r['compile_s']:.2f}", ins_s, f"{r['run_sum_s']:.3f}", clean, inc])
    lines += table(["Sprache", "Compile clean [s]", "Inkrementell [s]", "Summe Ø-Laufzeit [s]",
                    "Break-even vs. C (clean)", "Break-even vs. C (inkrementell)"], rows, "2,1,1,1,3,3")
    lines += ["Time-to-Result(N) = Compilezeit + N × Summe Ø-Laufzeit; Break-even nur definiert, wenn eine Variante über die zehn Benchmarks schneller läuft als C. Inkrementell nutzt die Rebuild-Zeit für `binarytrees`.", ""]

wm = ins.get("winner_matrix", {})
if wm.get("benchmarks"):
    lines += ["=== Gewinner-/Spezialisten-Matrix", "", wm.get("note", ""), ""]
    rows = []
    for b in wm["benchmarks"]:
        rows.append([b["benchmark"], b["winner_name"], f"{b['winner_time_s']:.4f}", b["second_name"],
                     f"{b['second_time_s']:.4f}", f"+{b['margin_second_pct']:.1f} %",
                     b["third_name"], f"{b['third_time_s']:.4f}", f"+{b['margin_third_pct']:.1f} %"])
    lines += table(["Benchmark", "Gewinner", "Zeit [s]", "Platz 2", "Zeit [s]", "Abstand",
                    "Platz 3", "Zeit [s]", "Abstand"], rows, "2,2,1,2,1,1,2,1,1")

rs = ins.get("ranking_sensitivity", {})
if rs.get("scenarios"):
    lines += ["=== Ranking-Sensitivität des gewichteten Scores", "", rs.get("normalization", ""), ""]
    mc = rs.get("monte_carlo", {}).get("ranking", {})
    rows = [[x["name"], f"{x['top1_pct']:.1f} %", f"{x['top3_pct']:.1f} %", f"{x['mean_rank']:.2f}",
             x.get("best_rank") or "–", x.get("worst_rank") or "–"]
            for _v, x in sorted(mc.items(), key=lambda kv: kv[1]["mean_rank"])]
    lines += ["Monte-Carlo: 20.000 unabhängige Gleichverteilungen der fünf Gewichte in [0; 5].", ""]
    lines += table(["Sprache", "P(Platz 1)", "P(Top 3)", "Ø Rang", "Bester Rang", "Schlechtester Rang"],
                   rows, "2,1,1,1,1,1")
    rows = []
    for key, sc in rs["scenarios"].items():
        w = sc["weights"]
        wtxt = "/".join(str(w.get(k, 0)) for k in rs["criteria"])
        top = " · ".join(f"{i}. {x['name']} ({x['score']:.1f})" for i, x in enumerate(sc["ranking"][:3], 1))
        rows.append([sc["label"], wtxt, top])
    lines += table(["Szenario", "Gewichte (Zeit/RSS/Compile/Tokens/Energie)", "Top 3 (Score)"], rows, "3,2,5")

ep = ins.get("effort_profile", {})
if ep.get("rows"):
    lines += ["=== Korrelationen und Aufwandsprofil", "", ep.get("note", ""), ""]
    rows = [[c["label"], f"{c['rho']:.2f}", c["n"], c["note"]]
            for c in ep.get("correlations", []) if c.get("rho") is not None]
    lines += table(["Paar", "Spearman ρ", "n", "Hinweis"], rows, "3,1,1,4")
    rows = [[r["language"], r["code_lines"], r["tokens"], f"{r['time_s']:.3f}",
             f"{r['time_x_tokens']:,.0f}".replace(",", "."),
             f"{r['eff_token']:.1f}" if r.get("eff_token") is not None else "–",
             f"{r['eff_line']:.1f}" if r.get("eff_line") is not None else "–"]
            for r in ep["rows"]]
    lines += ["Leistung pro Token = 1 / (Summe Ø-Laufzeit × Output-Tokens), normiert auf besten Wert = 100; Leistung pro Codezeile analog. Höher = besser.", ""]
    lines += table(["Sprache", "Codezeilen", "Output-Tokens", "Laufzeit [s]", "Zeit×Tokens",
                    "Eff./Token", "Eff./Zeile"], rows, "2,1,1,1,1,1,1")

eq = ins.get("equivalence", {})
if eq.get("pairs"):
    lines += ["=== Äquivalenztests (TOST) für die Spitzengruppe", "", eq.get("method", ""), "",
              "Spitzengruppe: " + ", ".join(eq.get("group_names", [])) + ".", ""]
    status_txt = {"equivalent": "praktisch gleichwertig", "different_faster": "Unterschied >5 % (A schneller)",
                  "different_slower": "Unterschied >5 % (B schneller)", "inconclusive": "unentschieden"}
    rows = [[p["a_name"], p["b_name"], f"{p['geo_speedup']:.3f}×",
             f"{p['ci90_low']:.3f}×–{p['ci90_high']:.3f}×", status_txt.get(p["status"], p["status"])]
            for p in eq["pairs"]]
    lines += table(["A", "B", "Geom. Faktor A/B", "90-%-CI", "Ergebnis (5-%-Grenze)"], rows, "2,2,1,2,3")

(ROOT / "docs" / "insights_section.adoc").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("geschrieben:", ROOT / "docs" / "insights_section.adoc")

# include in benchmark_results.adoc if missing
adoc = ROOT / "docs" / "benchmark_results.adoc"
s = adoc.read_text(encoding="utf-8")
inc = "include::insights_section.adoc[]\n\n"
if "include::insights_section.adoc[]" not in s:
    marker = "== Skalierung über Eingabegrößen"
    assert marker in s
    s = s.replace(marker, inc + marker, 1)
    adoc.write_text(s, encoding="utf-8")
    print("include in benchmark_results.adoc ergaenzt")
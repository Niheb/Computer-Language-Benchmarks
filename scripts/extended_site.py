"""Erzeugt die erweiterten HTML-Abschnitte fuer results/index.html (Ideen 1-16)."""
import html
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name, default=None):
    try:
        return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
    except Exception:
        return default if default is not None else {}


def E(x):
    return html.escape(str(x))


def badge(v):
    import build_results_site as site
    return site.badge(v)


def render_extended_html(d, st, cl):
    import build_results_site as site
    ext = _load("extended_metrics.json", {})
    binm = _load("binary_metrics.json", {})
    cbr = _load("compile_breakdown.json", {})
    hw = _load("hw_counters.json", {})
    thm = _load("thermal_results.json", {})
    llm = _load("llm_results.json", {})
    ins = _load("insights.json", {})
    out = []

    # 0) Kernaussagen
    headlines = ins.get("headlines", [])
    if headlines:
        items = "".join(f"<li>{E(h)}</li>" for h in headlines)
        out.append(f"""<h3 id="kernaussagen">Kernaussagen auf einen Blick</h3>
<p>Automatisch aus den aktuellen Messdaten erzeugte Kernaussagen (Details und Methodik in den folgenden
Abschnitten; Berechnung: <code>compute_insights.py</code> → <code>insights.json</code>).</p>
<ul class="insight-list">{items}</ul>""")

    # 1) Signifikanz-Matrix
    sm = ext.get("significance_matrix", {})
    svars = sm.get("variants", [])
    if svars:
        head = "".join(f"<th title='{E(site.LABEL.get(v, v))}'>{E(site.SHORT.get(v, v))}</th>" for v in svars)
        rows = []
        for a in svars:
            cells = []
            for b in svars:
                if a == b:
                    cells.append('<td style="background:#e2e8f0;color:#64748b">–</td>')
                    continue
                cell = sm.get("cells", {}).get(f"{a}|{b}", {})
                wins = cell.get("wins", 0)
                alpha = min(0.75, wins / 10.0 * 0.75)
                color = f"rgba(33,110,57,{alpha:.2f})"
                txt = "#fff" if wins >= 6 else "#0f172a"
                title = f"{site.LABEL.get(a,a)} signifikant schneller als {site.LABEL.get(b,b)}: {wins}/10 Benchmarks; geom. Speedup {cell.get('geo_speedup',0):.2f}×; nicht signifikant {cell.get('not_significant',0)}, signifikant langsamer {cell.get('losses',0)}"
                cells.append(f"<td style='background:{color};color:{txt}' title='{E(title)}'>{wins}</td>")
            rows.append(f"<tr><td style='text-align:left'><strong>{E(site.SHORT.get(a,a))}</strong></td>{''.join(cells)}</tr>")
        out.append(f"""<h3 id="signifikanz_matrix">Signifikanz-Matrix der optimierten Varianten</h3>
<p>Zellwert = Anzahl der Benchmarks (0–10), in denen die Zeilen-Variante signifikant schneller als die
Spalten-Variante ist (Bootstrap-95-%-CI des Speedups aus den Einzelwerten, 1500 Resamples; signifikant, wenn
das CI die 1 ausschließt). Dunklere Grün-Töne = mehr signifikante Siege; Tooltip enthält geom. Speedup und
Gegenrichtung. <span class="muted small">Berechnet mit <code>compute_extended_metrics.py</code> → <code>extended_metrics.json</code>.</span></p>
<div class="table-wrap"><table class="matrix-table"><thead><tr><th>Variante</th>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>""")

    # 2) Empirische Skalierungsexponenten
    cx = ext.get("complexity", {}).get("benchmarks", {})
    if cx:
        comp_vars = svars or list(next(iter(cx.values())).keys()) if cx else []
        head = "".join(f"<th title='{E(site.LABEL.get(v,v))}'>{E(site.SHORT.get(v,v))}</th>" for v in comp_vars)
        rows = []
        for bench in site.BENCH:
            per = cx.get(bench, {})
            cells = "".join(f"<td>{per[v]:.2f}</td>" if v in per and per[v] is not None else "<td>–</td>" for v in comp_vars)
            rows.append(f"<tr><td style='text-align:left'>{E(bench)}</td>{cells}</tr>")
        out.append(f"""<h3 id="komplexitaet">Empirische Komplexität (Skalierungsexponent)</h3>
<p>Log-log-Steigung der Laufzeit über die drei Eingabegrößen aus <code>scaling_results.json</code>
(1,00 = linear, 2,00 = quadratisch; höher = stärker überlinear). Sortiert wie die Variantenliste.</p>
<div class="table-wrap"><table><thead><tr><th>Benchmark</th>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>""")

    # 3) Optimierungsgewinn-Heatmap
    out.append("""<h3 id="optimierungsgewinn">Optimierungsgewinn je Benchmark</h3>
<figure class="chart"><div class="chart-host" data-chart="optimization-gain"></div>
<figcaption>Interaktive JavaScript-/SVG-Heatmap: Speedup optimiert / unoptimiert je Benchmark und Sprache
(log-Farbskala; &gt;1× = optimierte Fassung schneller). Im Browser aus den Messdaten gerendert; für den Bericht
erzeugt <code>plot_optimization_gain.py</code> zusätzlich <code>optimization_gain.svg</code>.</figcaption></figure>""")

    # 4) Performance pro Speicher
    mem = ext.get("memory_efficiency", [])
    if mem:
        rows = "".join(
            f"<tr><td>{i}</td><td>{badge(r['v'])}</td><td>{r['time_s']:.3f}</td><td>{r['rss_mib']:.1f}</td>"
            f"<td>{r['time_x_rss']:.1f}</td><td><strong>{r['eff']:.1f}</strong></td></tr>"
            for i, r in enumerate(mem, 1))
        out.append(f"""<h3 id="speichereffizienz">Performance pro Speicher</h3>
<p>Speichereffizienz = 1 / (geom. Mittel Zeitfaktor × Summe Peak-RSS), normiert auf den besten Wert = 100
(höher = besser). Zeit × RSS ist das reine Produkt aus Summenlaufzeit und Summen-RSS (kleiner = besser).
<span class="muted small">Berechnet mit <code>compute_extended_metrics.py</code>.</span></p>
<div class="table-wrap"><table><thead><tr><th>Rang</th><th>Variante</th><th class="num">Summe Ø-Zeit [s]</th>
<th class="num">Summe Peak-RSS [MiB]</th><th class="num">Zeit × RSS [s·MiB]</th><th class="num">Speichereffizienz</th></tr></thead>
<tbody>{rows}</tbody></table></div>""")

    # 5) Zuverlaessigkeit / Verifikation
    rel = ext.get("reliability", [])
    if rel:
        rows = "".join(
            f"<tr><td>{badge(r['v'])}</td><td>{r['verified']}/{r['total']}</td><td>{r['errors']}</td>"
            f"<td>{r['fallback']}</td><td>{r['benchmark_specific']}</td><td>{r['general']}</td><td>{r['original']}</td></tr>"
            for r in rel)
        out.append(f"""<h3 id="zuverlaessigkeit">Zuverlässigkeit und Verifikation</h3>
<p>Output-Verifikation je Variante: Anzahl der Benchmarks mit byteweise korrektem SHA-256-Hash
(<code>output_verified</code> / <code>output_verification.json</code>), Fehler sowie Verteilung der
Optimierungskategorien aus <code>optimization_matrix.json</code> (Fallback, benchmark-spezifisch, allgemein, Original).</p>
<div class="table-wrap"><table><thead><tr><th>Variante</th><th class="num">Verifiziert</th><th class="num">Fehler</th>
<th class="num">Fallbacks</th><th class="num">Benchmark-spezifisch</th><th class="num">Allgemein</th><th class="num">Original</th></tr></thead>
<tbody>{rows}</tbody></table></div>""")

    # 6) Toolchain-/Abhaengigkeitsmatrix
    tc = ext.get("toolchain", [])
    if tc:
        rows = "".join(
            f"<tr><td><strong>{E(r['language'])}</strong></td><td>{E(r['compiler'])}</td><td>{E(r['version'])}</td>"
            f"<td style='text-align:left'>{E(r['libraries'])}</td><td style='text-align:left'>{E(r['runtime'])}</td>"
            f"<td style='text-align:left'>{E(r['build'])}</td></tr>" for r in tc)
        out.append(f"""<h3 id="toolchain">Toolchain- und Abhängigkeitsmatrix</h3>
<p>Compiler, Versionen, externe Bibliotheken, Laufzeitabhängigkeit und Build-System je Sprache
(Quellen: Build-Skripte, Paketmanifeste, Umgebungsmanifest).</p>
<div class="table-wrap"><table><thead><tr><th>Sprache</th><th>Compiler</th><th>Version</th>
<th style='text-align:left'>Externe Bibliotheken</th><th style='text-align:left'>Laufzeit</th><th style='text-align:left'>Build</th></tr></thead>
<tbody>{rows}</tbody></table></div>""")

    # 7) Gewichteter Gesamtscore (interaktiv, 7 kompilierte Sprachen)
    ct = _load("compile_times.json", {}).get("variants", {})
    ot = _load("output_tokens.json", {}).get("variants", {})
    en = _load("energy_results.json", {})
    en_variants = en.get("variants") if "variants" in en else (en.get("benchmarks", {}).get("binarytrees", {}).get("variants", {}))
    score_rows = []
    for name, unopt, opt in site.LANG_PAIRS:
        if opt not in ct or opt not in ot or opt not in en_variants:
            continue
        score_rows.append({
            "name": name, "opt": opt,
            "time": st[opt]["tsum"], "rss": st[opt]["rsum"],
            "compile": ct[opt]["median"], "tokens": ot[opt]["total"],
            "energy": en_variants[opt].get("perf_per_watt_rel") or 0.0,
        })
    if score_rows:
        data_json = json.dumps(score_rows, ensure_ascii=False)
        out.append(f"""<h3 id="gewichteter_score">Gewichteter Gesamtscore</h3>
<p>Interaktive Gewichtung (0–5) der Kriterien Geschwindigkeit, Speicher, Compilezeit, Output-Tokens und
Energie/Performance pro Watt für die sieben optimierten kompilierten Sprachen. Jedes Kriterium wird auf
den besten Wert = 1 normiert (bei Zeit, RSS, Compilezeit und Tokens: kleiner = besser; bei Energie: höher = besser),
der Score ist der gewichtete Mittelwert × 100 (höher = besser). Die Tabelle sortiert sich live.</p>
<div class="toolbar score-controls" id="score-controls">
<label>Geschwindigkeit <input type="range" id="score-w-time" min="0" max="5" value="3" step="1"><span id="score-v-time">3</span></label>
<label>Speicher <input type="range" id="score-w-rss" min="0" max="5" value="1" step="1"><span id="score-v-rss">1</span></label>
<label>Compilezeit <input type="range" id="score-w-compile" min="0" max="5" value="2" step="1"><span id="score-v-compile">2</span></label>
<label>Output-Tokens <input type="range" id="score-w-tokens" min="0" max="5" value="2" step="1"><span id="score-v-tokens">2</span></label>
<label>Energie <input type="range" id="score-w-energy" min="0" max="5" value="2" step="1"><span id="score-v-energy">2</span></label>
</div>
<div class="table-wrap"><table><thead><tr><th>Rang</th><th>Sprache</th><th class="num">Score (0–100)</th>
<th class="num">Zeit [s]</th><th class="num">RSS [MiB]</th><th class="num">Compile [s]</th><th class="num">Tokens</th>
<th class="num">Energie (rel.)</th></tr></thead><tbody id="score-body"></tbody></table></div>
<script>
(function() {{
  var DATA = {data_json};
  var keys = ["time", "rss", "compile", "tokens", "energy"];
  var best = {{}};
  keys.forEach(function(k) {{
    if (k === "energy") {{
      best[k] = Math.max.apply(null, DATA.map(function(r) {{ return r[k]; }}));
    }} else {{
      best[k] = Math.min.apply(null, DATA.map(function(r) {{ return r[k]; }}));
    }}
  }});
  function norm(r, k) {{
    if (k === "energy") return best[k] > 0 ? r[k] / best[k] : 0;
    return r[k] > 0 ? best[k] / r[k] : 0;
  }}
  function rebuild() {{
    var w = {{}};
    keys.forEach(function(k) {{
      var el = document.getElementById("score-w-" + k);
      w[k] = parseFloat(el.value);
      document.getElementById("score-v-" + k).textContent = String(w[k]);
    }});
    var total = keys.reduce(function(s, k) {{ return s + w[k]; }}, 0) || 1;
    var rows = DATA.map(function(r) {{
      var score = keys.reduce(function(s, k) {{ return s + w[k] * norm(r, k); }}, 0) / total * 100;
      return {{r: r, score: score}};
    }});
    rows.sort(function(a, b) {{ return b.score - a.score; }});
    var html = "";
    rows.forEach(function(x, i) {{
      var r = x.r;
      html += "<tr><td><strong>" + (i + 1) + "</strong></td><td><strong>" + r.name + "</strong></td>" +
        "<td><strong>" + x.score.toFixed(1) + "</strong></td><td>" + r.time.toFixed(3) + "</td><td>" +
        r.rss.toFixed(1) + "</td><td>" + r.compile.toFixed(2) + "</td><td>" + r.tokens + "</td><td>" +
        r.energy.toFixed(1) + "</td></tr>";
    }});
    document.getElementById("score-body").innerHTML = html;
  }}
  keys.forEach(function(k) {{
    document.getElementById("score-w-" + k).addEventListener("input", rebuild);
  }});
  rebuild();
}})();
</script>""")

    # 8/9 energy/scaling combobox handled in build_results_site; skip here

    # 10) Binary-Groesse und Kaltstart
    bm = binm.get("variants", {})
    if bm:
        rows = []
        for v in site.SITE_ORDER:
            if v not in bm:
                continue
            r = bm[v]
            if r.get("compiled"):
                size = f"{r['size_mib']:.3f} MiB"
                libs = ", ".join(r.get("external_libs", [])) or "–"
            else:
                size = "Skript (Runtime)"
                libs = "Runtime-Wrapper"
            stms = f"{r['startup_median_ms']:.2f}" if r.get("startup_median_ms") is not None else "–"
            rows.append(f"<tr><td>{badge(v)}</td><td>{size}</td><td style='text-align:left' class='muted small'>{E(libs)}</td><td>{stms}</td></tr>")
        out.append(f"""<h3 id="binarymetriken">Binary-Größe und Kaltstart-Latenz</h3>
<p>Binary-Größe = Summe der 10 Programme in <code>build/&lt;variante&gt;</code> (nur kompilierte Varianten);
externe Shared Libraries = Union aus <code>ldd</code> ohne glibc-Kern; Kaltstart = Median aus 3 Läufen von
<code>pidigits 1</code> mit <code>bench_runner</code> in ms (inkl. Prozessstart, Laufzeit-Initialisierung und Ausgabe).
<span class="muted small">Messung: <code>measure_binary_metrics.py</code> → <code>binary_metrics.json</code>.</span></p>
<div class="table-wrap"><table><thead><tr><th>Variante</th><th class="num">Binary-Größe</th>
<th style='text-align:left'>Externe Shared Libraries</th><th class="num">Kaltstart [ms]</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>""")

    # 11) Compilezeit je Programm + inkrementell
    per = cbr.get("per_program_s", {})
    if per:
        cvars = cbr.get("variants", [])
        labels = cbr.get("labels", {})
        head = "".join(f"<th>{E(labels.get(v, v))}</th>" for v in cvars)
        rows = []
        for b in site.BENCH:
            cells = "".join(f"<td>{per.get(b, {}).get(v):.2f}</td>" if per.get(b, {}).get(v) is not None else "<td>–</td>" for v in cvars)
            rows.append(f"<tr><td style='text-align:left'>{E(b)}</td>{cells}</tr>")
        inc = cbr.get("incremental_s", {})
        inc_rows = "".join(
            f"<tr><td>{E(labels.get(v, v))}</td><td>{d.get('clean_binarytrees_s'):.3f}</td>"
            f"<td>{d.get('incremental_s'):.3f}</td><td>{d.get('incremental_s')/d.get('clean_binarytrees_s'):.2f}×</td></tr>"
            if d.get("clean_binarytrees_s") else "" for v, d in inc.items())
        out.append(f"""<h3 id="compile_breakdown">Compilezeit je Programm und inkrementeller Rebuild</h3>
<p>Compilezeit je Benchmark für die optimierten Fassungen der kompilierten Sprachen (sauberer Build;
Rust aus Cargo-Timing-Bericht, die übrigen aus einzelnen Build-Aufrufen). Darunter die inkrementelle
Rebuild-Zeit für <code>binarytrees</code> nach Berühren der Quelle. Einheit: Sekunden.
<span class="muted small">Messung: <code>measure_compile_breakdown.py</code> → <code>compile_breakdown.json</code>.</span></p>
<div class="table-wrap"><table><thead><tr><th>Benchmark</th>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<h4>Inkrementeller Rebuild (binarytrees)</h4>
<div class="table-wrap"><table><thead><tr><th>Variante</th><th class="num">Clean binarytrees [s]</th>
<th class="num">Inkrementell [s]</th><th class="num">Faktor clean/inkrementell</th></tr></thead><tbody>{inc_rows}</tbody></table></div>""")

    # 12) Time-to-Result
    ttr = ext.get("time_to_result", [])
    if ttr:
        rows = "".join(
            f"<tr><td>{E(r['language'])}</td><td>{('%.2f' % r['compile_s']) if r.get('compile_s') is not None else '– (kein Compile)'}</td>"
            f"<td>{r['run_s']:.3f}</td><td><strong>{r['total_s']:.3f}</strong></td><td>{r['compile_share_pct']:.1f} %</td></tr>"
            for r in ttr)
        out.append(f"""<h3 id="time_to_result">Time-to-Result (Compilezeit + Laufzeit)</h3>
<p>Summe aus optimierter Compilezeit (Median, kompilierte Sprachen) und Summe der Ø-Laufzeit über die zehn
Benchmarks. Python und JavaScript haben keine Compilezeit (Wrapper/Interpreter), daher entspricht
Time-to-Result dort der Laufzeit. Sortiert nach Time-to-Result aufsteigend.</p>
<div class="table-wrap"><table><thead><tr><th>Sprache</th><th class="num">Compilezeit opt. [s]</th>
<th class="num">Summe Ø-Laufzeit opt. [s]</th><th class="num">Time-to-Result [s]</th><th class="num">Compile-Anteil</th></tr></thead>
<tbody>{rows}</tbody></table></div>""")

    # 13) Hardware-Zaehler (Mehrtest-Struktur mit Combobox)
    hw_bench = hw.get("benchmarks", {}) if hw else {}
    if not hw_bench and hw.get("variants"):
        hw_bench = {hw.get("benchmark", "binarytrees"): {
            "args": hw.get("args", []), "stdin": None, "variants": hw.get("variants", {})}}
    hw_tests = [t for t in (hw.get("tests") or list(hw_bench.keys())) if t in hw_bench and hw_bench[t].get("variants")]
    if hw_tests:
        hw_options = "".join(f'<option value="{E(t)}">{E(t)}</option>' for t in hw_tests)
        hw_panels = []
        for idx, test in enumerate(hw_tests):
            binfo = hw_bench[test]
            hwc = binfo.get("variants", {})
            rows = []
            for v in site.SITE_ORDER:
                if v not in hwc:
                    continue
                r = hwc[v]
                c = r.get("counts", {})
                ins_c = c.get("instructions:u")
                cyc_c = c.get("cycles:u")
                def fmt(x): return f"{x/1e9:.2f}" if x is not None else "–"
                def pct(x): return f"{x:.2f}" if x is not None else "–"
                n_runs = r.get("n_runs") or len(r.get("runs") or []) or 1
                ipc = r.get("ipc")
                rows.append(f"<tr><td>{badge(v)}</td><td class=\"num\">{n_runs}</td>"
                            f"<td class=\"num\">{fmt(ins_c)}</td><td class=\"num\">{fmt(cyc_c)}</td>"
                            f"<td class=\"num\">{ipc:.2f}</td><td class=\"num\">{pct(r.get('branch_miss_pct'))}</td>"
                            f"<td class=\"num\">{pct(r.get('cache_miss_pct'))}</td></tr>" if ipc is not None else
                            f"<tr><td>{badge(v)}</td><td class=\"num\">{n_runs}</td>"
                            f"<td class=\"num\">{fmt(ins_c)}</td><td class=\"num\">{fmt(cyc_c)}</td>"
                            f"<td class=\"num\">–</td><td class=\"num\">–</td><td class=\"num\">–</td></tr>")
            args_txt = " ".join(map(str, binfo.get("args") or [])) or "–"
            stdin_txt = binfo.get("stdin") or "–"
            hidden = "" if idx == 0 else " hidden"
            hw_panels.append(f"""<div class="hw-test-panel" data-test="{E(test)}"{hidden}>
<p class="muted small">Test: <code>{E(test)}</code> · Argument(e): <code>{E(args_txt)}</code> · stdin: <code>{E(stdin_txt)}</code> ·
{len(hwc)} Varianten; Zähler = Median der Läufe, n = Anzahl Läufe.</p>
<div class="table-wrap"><table>
<thead><tr><th>Variante</th><th class="num">n</th><th class="num">Instruktionen [Mrd]</th><th class="num">Zyklen [Mrd]</th>
<th class="num">IPC</th><th class="num">Branch-Misses [%]</th><th class="num">Cache-Misses [%]</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div></div>""")
        hw_block = f"""<h3 id="hardwarezaehler">Hardware-Zähler (perf stat)</h3>
<p>Gemessen mit <code>perf stat -e instructions:u,cycles:u,branches:u,branch-misses:u,cache-references:u,cache-misses:u</code>.
Instruktionen und Zyklen in Milliarden, IPC = Instruktionen / Zyklen, Branch-/Cache-Misses in Prozent der Referenzereignisse.
Standardmessung: alle zehn Benchmarks für die sieben optimierten kompilierten Varianten mit 2 Läufen je Zelle (Median);
für <code>binarytrees</code> kommen die 11 unoptimierten Varianten aus der ersten Ein-Run-Messung hinzu. Test über die Combobox wählbar.
<span class="muted small">Messung: <code>measure_hw_counters.py</code> → <code>hw_counters.json</code>.</span></p>
<div class="parallel-picker" style="display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;margin:.5rem 0 .9rem">
<label for="hw-test-select"><strong>Benchmark-Test wählen:</strong></label>
<select id="hw-test-select" style="font:inherit;padding:.35rem .6rem;border:1px solid #cbd5e1;border-radius:7px;background:#fff;color:#1b2733">{hw_options}</select>
</div>
{''.join(hw_panels)}
<script>
(function() {{
  var sel = document.getElementById("hw-test-select");
  if (!sel) return;
  var panels = document.querySelectorAll(".hw-test-panel");
  function update() {{
    for (var i = 0; i < panels.length; i++) {{
      panels[i].hidden = panels[i].getAttribute("data-test") !== sel.value;
    }}
  }}
  sel.addEventListener("change", update);
  update();
}})();
</script>"""
        out.append(hw_block)

    # 14) Thermik / Dauerlast
    tv = thm.get("variants", {})
    if tv:
        rows = "".join(
            f"<tr><td>{badge(v)}</td><td>{r['mean_s']:.3f}</td><td>{r['drift_pct']:+.2f} %</td>"
            f"<td>{r['temp_start_c']:.2f}</td><td>{r['temp_max_c']:.2f}</td><td>{r['temp_rise_c']:+.2f}</td>"
            f"<td>{r['mhz_mean']:.0f} / {r['mhz_min']:.0f} / {r['mhz_max']:.0f}</td></tr>"
            for v, r in tv.items())
        out.append(f"""<h3 id="thermik">Temperatur- und Dauerlastverhalten</h3>
<p>{thm.get('runs_per_variant',3)} direkt aufeinanderfolgende Läufe von <code>{E(thm.get('benchmark','fannkuchredux'))}</code>
je optimierter Variante; Temperatur (k10temp) und CPU-MHz alle 0,2 s gesampelt. Drift = (letzter Lauf / erster Lauf − 1) × 100;
MHz als Ø / Min / Max. <span class="muted small">Messung: <code>measure_thermal.py</code> → <code>thermal_results.json</code>.</span></p>
<div class="table-wrap"><table><thead><tr><th>Variante</th><th class="num">Ø-Laufzeit [s]</th><th class="num">Drift</th>
<th class="num">Start [°C]</th><th class="num">Max [°C]</th><th class="num">Anstieg [°C]</th><th class="num">CPU-MHz Ø/Min/Max</th></tr></thead>
<tbody>{rows}</tbody></table></div>""")

    # 15) Code-Qualitaet, Sicherheits- und Aufwandsprofil
    cq = ext.get("code_quality", [])
    if cq:
        eff_map = {r["language"]: r for r in ins.get("effort_profile", {}).get("rows", [])}
        rows = []
        for r in cq:
            e = eff_map.get(r.get("language"), {})
            def f2(x, fmt="{:.2f}"):
                return fmt.format(x) if x is not None else "–"
            rows.append(
                f"<tr><td><strong>{E(r['language'])}</strong></td><td>{E(r['memory_model'])}</td><td>{E(r['safety'])}</td>"
                f"<td class='num'>{r['unsafe_hits']}</td><td class='num'>{r['ffi_hits']}</td><td>{E(r['concurrency'])}</td>"
                f"<td class='num'>{r['code_lines']}</td><td class='num'>{r['tokens'] if r.get('tokens') is not None else '–'}</td>"
                f"<td class='num'>{f2(e.get('time_s'), '{:.3f}')}</td>"
                f"<td class='num'>{f2(e.get('time_x_tokens'), '{:,.0f}').replace(',', '.')}</td>"
                f"<td class='num'><strong>{f2(e.get('eff_token'), '{:.1f}')}</strong></td>"
                f"<td class='num'><strong>{f2(e.get('eff_line'), '{:.1f}')}</strong></td></tr>")
        out.append(f"""<h3 id="codequalitaet">Code-Qualität, Sicherheits- und Aufwandsprofil</h3>
<p>Qualitatives Profil je Sprache (Speichermodell, Typsicherheit, Parallelitätsmodell), rohe Markerzählungen in den
optimierten Quellen (<code>unsafe</code>-Treffer in Rust/C#, FFI-/Extern-Marker wie <code>extern</code>, <code>DllImport</code>,
<code>ctypes</code>, <code>#cgo</code>, <code>import "C"</code> u. a.) sowie Aufwands-/Leistungskennzahlen:
Summe Ø-Laufzeit, Zeit×Tokens und die auf den besten Wert normierten Effizienzen pro Token bzw. pro Codezeile (höher = besser).
<span class="muted small">Berechnet mit <code>compute_extended_metrics.py</code> und <code>compute_insights.py</code>.</span></p>
<div class="table-wrap"><table><thead><tr><th>Sprache</th><th style='text-align:left'>Speichermodell</th><th style='text-align:left'>Typsicherheit</th>
<th class="num">Unsafe-Treffer</th><th class="num">FFI-Treffer</th><th style='text-align:left'>Parallelität</th>
<th class="num">Codezeilen</th><th class="num">Output-Tokens</th><th class="num">Laufzeit [s]</th>
<th class="num">Zeit×Tokens</th><th class="num">Eff./Token</th><th class="num">Eff./Zeile</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>""")

    # 16) LLM-Generierungsbenchmark
    runs = llm.get("runs", [])
    if llm.get("status") == "done" and runs:
        rows = "".join(
            f"<tr><td>{E(r.get('benchmark',''))}</td><td>{E(r.get('language',''))}</td><td>{E(r.get('status',''))}</td>"
            f"<td>{r.get('eval_count','–')}</td><td>{r.get('generation_s','–') if r.get('generation_s') is None else format(r['generation_s'],'.2f')}</td>"
            f"<td>{r.get('compile_s','–') if r.get('compile_s') is None else format(r['compile_s'],'.2f')}</td>"
            f"<td>{r.get('run_s','–') if r.get('run_s') is None else format(r['run_s'],'.3f')}</td>"
            f"<td>{'ja' if r.get('output_verified') else 'nein'}</td></tr>" for r in runs)
        out.append(f"""<h3 id="llm_benchmark">LLM-Generierungsbenchmark</h3>
<p>Modell <code>{E(llm.get('model',''))}</code> erzeugt Programme je Sprache/Benchmark; gemessen werden
Output-Tokens (<code>eval_count</code>), Generierungsdauer, Compile-/Laufzeit und SHA-256-Verifikation.
<span class="muted small">Skript: <code>run_llm_benchmark.py</code> → <code>llm_results.json</code>.</span></p>
<div class="table-wrap"><table><thead><tr><th>Benchmark</th><th>Sprache</th><th>Status</th><th class="num">Tokens</th>
<th class="num">Gen. [s]</th><th class="num">Compile [s]</th><th class="num">Lauf [s]</th><th>Verifiziert</th></tr></thead>
<tbody>{rows}</tbody></table></div>""")
    else:
        reason = E(llm.get("reason", "noch nicht ausgeführt"))
        out.append(f"""<h3 id="llm_benchmark">LLM-Generierungsbenchmark</h3>
<div class="note"><strong>Status: {E(llm.get('status','pending'))}.</strong> {reason}<br>
Der Harness <code>run_llm_benchmark.py</code> ist vorbereitet und kann mit einem erreichbaren Modell gestartet werden, z. B.:<br>
<code>python3 run_llm_benchmark.py --run --model qwen3.8:27b --benchmarks fannkuchredux --languages c,python,javascript --trials 1</code><br>
Er misst Output-Tokens (<code>eval_count</code>), Generierungsdauer, Compile-/Laufzeit und prüft die Ausgabe per SHA-256.
Sobald <code>llm_results.json</code> Ergebnisse enthält, erscheint hier automatisch die Tabelle.</div>""")


    # 17) Break-even / Amortisation
    be = ins.get("break_even", {})
    if be.get("rows"):
        def be_txt(x):
            return f"{x:.1f} Durchläufe" if x is not None else "nie"
        be_rows = []
        for r in be["rows"]:
            base_run = next((x["run_sum_s"] for x in be["rows"] if x["variant"] == be.get("baseline")), None)
            if r["variant"] == be.get("baseline"):
                clean = "Baseline"
                inc = "Baseline"
            else:
                clean = be_txt(r.get("break_even_clean_vs_c_suites"))
                inc = be_txt(r.get("break_even_incremental_vs_c_suites"))
                slower = base_run is not None and r["run_sum_s"] >= base_run
                if r.get("break_even_clean_vs_c_suites") is None and slower:
                    clean = "nie (C dominiert)" if r.get("always_worse_than_c_clean") else "nie (langsamer als C)"
                if r.get("break_even_incremental_vs_c_suites") is None and slower:
                    inc = "nie (langsamer als C)"
            inc_val = f"{r['incremental_s']:.2f}" if r.get("incremental_s") is not None else "–"
            be_rows.append(
                f"<tr><td><strong>{E(r['language'])}</strong></td>"
                f"<td class='num'>{r['compile_s']:.2f}</td><td class='num'>{inc_val}</td>"
                f"<td class='num'>{r['run_sum_s']:.3f}</td><td>{E(clean)}</td><td>{E(inc)}</td></tr>")
        out.append(f"""<h3 id="break_even">Break-even / Amortisation: Time-to-Result über N Durchläufe</h3>
<p>{E(be.get('note', ''))}</p>
<figure class="chart"><div class="chart-host" data-chart="break-even"></div>
<figcaption>Time-to-Result(N) = Compilezeit + N × Summe Ø-Laufzeit über die zehn Benchmarks; links Clean-Build, rechts
inkrementeller Rebuild. Logarithmische Achsen; Linien = kompilierte optimierte Sprachen, Baseline C.</figcaption></figure>
<div class="table-wrap"><table><thead><tr><th>Sprache</th><th class="num">Compile clean [s]</th>
<th class="num">Inkrementell [s]</th><th class="num">Summe Ø-Laufzeit [s]</th>
<th>Break-even vs. C (clean)</th><th>Break-even vs. C (inkrementell)</th></tr></thead>
<tbody>{''.join(be_rows)}</tbody></table></div>""")

    # 18) Gewinner-/Spezialisten-Matrix
    wm = ins.get("winner_matrix", {})
    if wm.get("benchmarks"):
        wm_rows = []
        for b in wm["benchmarks"]:
            wm_rows.append(
                f"<tr><td><strong>{E(b['benchmark'])}</strong></td><td>{E(b['winner_name'])}</td>"
                f"<td class='num'>{b['winner_time_s']:.4f}</td>"
                f"<td>{E(b['second_name'])}</td><td class='num'>{b['second_time_s']:.4f}</td>"
                f"<td class='num'>+{b['margin_second_pct']:.1f} %</td>"
                f"<td>{E(b['third_name'])}</td><td class='num'>{b['third_time_s']:.4f}</td>"
                f"<td class='num'>+{b['margin_third_pct']:.1f} %</td></tr>")
        out.append(f"""<h3 id="gewinner_matrix">Gewinner-/Spezialisten-Matrix</h3>
<p>{E(wm.get('note', ''))}</p>
<figure class="chart"><div class="chart-host" data-chart="winner-matrix"></div>
<figcaption>Zeit relativ zum schnellsten Kandidaten je Benchmark (logarithmische Farbskala; 1,00× = Gewinner).</figcaption></figure>
<div class="table-wrap"><table><thead><tr><th>Benchmark</th><th>Gewinner</th><th class="num">Zeit [s]</th>
<th>Platz 2</th><th class="num">Zeit [s]</th><th class="num">Abstand</th>
<th>Platz 3</th><th class="num">Zeit [s]</th><th class="num">Abstand</th></tr></thead>
<tbody>{''.join(wm_rows)}</tbody></table></div>""")

    # 19) Ranking-Sensitivitaet
    rs = ins.get("ranking_sensitivity", {})
    if rs.get("scenarios"):
        mc = rs.get("monte_carlo", {}).get("ranking", {})
        mc_rows = "".join(
            f"<tr><td><strong>{E(x['name'])}</strong></td><td class='num'>{x['top1_pct']:.1f} %</td>"
            f"<td class='num'>{x['top3_pct']:.1f} %</td><td class='num'>{x['mean_rank']:.2f}</td>"
            f"<td class='num'>{x['best_rank'] or '–'}</td><td class='num'>{x['worst_rank'] or '–'}</td></tr>"
            for _v, x in sorted(mc.items(), key=lambda kv: kv[1]["mean_rank"]))
        sc_rows = []
        for key, sc in rs["scenarios"].items():
            w = sc["weights"]
            wtxt = "/".join(str(w.get(k, 0)) for k in rs["criteria"])
            top = " · ".join(f"{i}. {E(x['name'])} ({x['score']:.1f})" for i, x in enumerate(sc["ranking"][:3], 1))
            sc_rows.append(f"<tr><td>{E(sc['label'])}</td><td><code>{E(wtxt)}</code></td><td>{top}</td></tr>")
        out.append(f"""<h3 id="ranking_sensitivitaet">Ranking-Sensitivität des gewichteten Scores</h3>
<p>Der gewichtete Score aus Geschwindigkeit, Speicher, Compilezeit, Output-Tokens und Energie wird unter
verschiedenen Gewichtungen und 20.000 Zufallsgewichtungen (unabhängig gleichverteilt in [0; 5]) ausgewertet.
{rs.get('normalization', '')} <span class="muted small">Berechnung: <code>compute_insights.py</code> → <code>insights.json</code>.</span></p>
<figure class="chart"><div class="chart-host" data-chart="ranking-sensitivity"></div>
<figcaption>Rangverteilung je Sprache unter 20.000 Zufallsgewichtungen; Sortierung nach mittlerem Rang.</figcaption></figure>
<div class="table-wrap"><table><thead><tr><th>Sprache</th><th class="num">P(Platz 1)</th><th class="num">P(Top 3)</th>
<th class="num">Ø Rang</th><th class="num">Bester Rang</th><th class="num">Schlechtester Rang</th></tr></thead>
<tbody>{mc_rows}</tbody></table></div>
<h4>Szenarien (Gewichte Geschwindigkeit/Speicher/Compile/Tokens/Energie)</h4>
<div class="table-wrap"><table><thead><tr><th>Szenario</th><th>Gewichte</th><th>Top 3 (Score)</th></tr></thead>
<tbody>{''.join(sc_rows)}</tbody></table></div>""")

    # 20) Korrelationen
    ep = ins.get("effort_profile", {})
    if ep.get("rows"):
        corr_rows = "".join(
            f"<tr><td>{E(c['label'])}</td><td class='num'>{c['rho']:.2f}</td><td class='num'>{c['n']}</td>"
            f"<td>{E(c['note'])}</td></tr>" for c in ep.get("correlations", []) if c.get("rho") is not None)
        out.append(f"""<h3 id="korrelationen">Korrelationen: Laufzeit, Compilezeit, Tokens und Aufwand</h3>
<p>Spearman-Rangkorrelationen zwischen Gesamtlaufzeit und Aufwands-/Toolchain-Kennzahlen der optimierten Fassungen.
{ep.get('note', '')}</p>
<figure class="chart"><div class="chart-host" data-chart="effort-correlation"></div>
<figcaption>Links: Compilezeit vs. Laufzeit der kompilierten Varianten; rechts: Output-Tokens vs. Laufzeit aller neun
optimierten Varianten (Python rechts oben mit 331 s).</figcaption></figure>
<div class="table-wrap"><table><thead><tr><th>Paar</th><th class="num">Spearman ρ</th><th class="num">n</th><th>Hinweis</th></tr></thead>
<tbody>{corr_rows}</tbody></table></div>""")

    # 21) TOST-Aequivalenz
    eq = ins.get("equivalence", {})
    if eq.get("pairs"):
        status_txt = {"equivalent": "praktisch gleichwertig", "different_faster": "Unterschied >5 % (A schneller)",
                      "different_slower": "Unterschied >5 % (B schneller)", "inconclusive": "unentschieden"}
        eq_rows = "".join(
            f"<tr><td><strong>{E(p['a_name'])}</strong></td><td><strong>{E(p['b_name'])}</strong></td>"
            f"<td class='num'>{p['geo_speedup']:.3f}×</td>"
            f"<td class='num'>{p['ci90_low']:.3f}×–{p['ci90_high']:.3f}×</td>"
            f"<td>{E(status_txt.get(p['status'], p['status']))}</td></tr>" for p in eq["pairs"])
        out.append(f"""<h3 id="aequivalenz">Äquivalenztests (TOST) für die Spitzengruppe</h3>
<p>{E(eq.get('method', ''))} Spitzengruppe: {E(', '.join(eq.get('group_names', [])))}.
Ergebnis: {eq.get('summary', {}).get('equivalent', 0)} äquivalent, {eq.get('summary', {}).get('different', 0)}
mit Unterschied &gt;5 %, {eq.get('summary', {}).get('inconclusive', 0)} unentschieden.
<span class="muted small">Berechnung: <code>compute_insights.py</code> → <code>insights.json</code>.</span></p>
<div class="table-wrap"><table><thead><tr><th>A</th><th>B</th><th class="num">Geom. Faktor A/B</th>
<th class="num">90-%-CI</th><th>Ergebnis (5-%-Grenze)</th></tr></thead>
<tbody>{eq_rows}</tbody></table></div>""")

    return "\n".join(out)
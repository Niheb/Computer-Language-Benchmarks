/* Zeichnet alle Diagramme der Ergebnis-Website als SVG im Browser.
   Datenquelle: window.BENCH_SITE (aus assets/site-data.js). Keine externen Bibliotheken. */
(function () {
  "use strict";
  const S = window.BENCH_SITE;
  if (!S) return;
  const NS = "http://www.w3.org/2000/svg";
  const SITE_EN = (document.documentElement.getAttribute("lang") || "de").toLowerCase().startsWith("en");
  function TXT(de, en) { return SITE_EN ? en : de; }
  const BENCH = S.benchmarks, VARIANTS = S.variants, LABEL = S.labels,
        SHORT = S.short, COLORS = S.colors, ORIGINALS = new Set(S.originals);
  const LABEL_EN = S.labelsEn || {}, SHORT_EN = S.shortEn || {};
  function lab(v) { return SITE_EN ? (LABEL_EN[v] || LABEL[v]) : LABEL[v]; }
  function shortLab(v) { return SITE_EN ? (SHORT_EN[v] || SHORT[v]) : SHORT[v]; }
  const LOG_TICKS = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5,
                     10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000];
  const RUNTIME_VARIANTS = new Set(["python_jit", "python_opt", "javascript", "javascript_opt"]);
  const RUNTIME_BEST = new Set(["python", "javascript"]);
  const NATIVE_UNOPT = ["c", "cpp", "rust", "blood_orig", "goose", "go", "csharp"];
  const RUNTIME_UNOPT = ["python_jit", "javascript"];
  const BEST_PAIRS = { c: ["c", "c_opt"], cpp: ["cpp", "cpp_opt"], rust: ["rust", "rust_opt"],
    blood: ["blood_orig", "blood"], goose: ["goose", "goose_opt"], go: ["go", "go_opt"],
    csharp: ["csharp", "csharp_opt"], python: ["python_jit", "python_opt"],
    javascript: ["javascript", "javascript_opt"] };
  function groupOf(v) {
    return (RUNTIME_VARIANTS.has(v) || RUNTIME_BEST.has(v)) ? "runtime" : "native";
  }
  function filterGroup(list, group) {
    return !group || group === "all" ? list.slice() : list.filter(v => groupOf(v) === group);
  }
  function groupLabel(group) {
    return group === "runtime" ? TXT("Runtime/JIT-Sprachen (Python, JavaScript)", "Runtime/JIT languages (Python, JavaScript)") :
           group === "native" ? TXT("Native/kompilierte Sprachen", "Native/compiled languages") : TXT("Alle Sprachen", "All languages");
  }
  function groupShort(group) {
    return group === "runtime" ? TXT("Runtime/JIT", "Runtime/JIT") : group === "native" ? TXT("Native", "Native") : TXT("Alle", "All");
  }
  function hostGroup(host) { return host.getAttribute("data-group") || "all"; }

  /* ---------- Hilfsfunktionen ---------- */
  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    if (attrs) for (const k in attrs) {
      const v = attrs[k];
      if (v === undefined || v === null || v === false) continue;
      e.setAttribute(k, v);
    }
    if (parent) parent.appendChild(e);
    return e;
  }
  function text(parent, x, y, str, attrs) {
    const t = el("text", Object.assign({ x: x, y: y }, attrs || {}), parent);
    t.textContent = str;
    return t;
  }
  function multiText(parent, x, y, str, attrs, lineH) {
    String(str).split("\n").forEach((line, i) => text(parent, x, y + i * lineH, line, attrs));
  }
  function svgRoot(host, W, H, label) {
    host.innerHTML = "";
    const svg = el("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": label || "" });
    host.appendChild(svg);
    return svg;
  }
  function linScale(d0, d1, r0, r1) {
    return v => r0 + (v - d0) / (d1 - d0) * (r1 - r0);
  }
  function logScale(d0, d1, r0, r1) {
    const a = Math.log(d0), b = Math.log(d1);
    return v => r0 + (Math.log(v) - a) / (b - a) * (r1 - r0);
  }
  function g4(x, sig) { return String(Number(Number(x).toPrecision(sig || 4))); }
  function tickStr(t) { return String(Number(t.toPrecision(3))); }
  function stepLabel(t) { return Number.isInteger(t) ? String(t) : String(Number(t.toPrecision(3))); }
  function niceStep(maxVal, target) {
    const raw = maxVal / target;
    const mag = Math.pow(10, Math.floor(Math.log10(raw)));
    const norm = raw / mag;
    let m;
    if (norm <= 1) m = 1; else if (norm <= 2) m = 2; else if (norm <= 2.5) m = 2.5; else if (norm <= 5) m = 5; else m = 10;
    return m * mag;
  }

  /* ---------- Tooltip ---------- */
  let tipEl = null;
  function showTip(ev, str) {
    if (!tipEl) {
      tipEl = document.createElement("div");
      tipEl.className = "chart-tooltip";
      document.body.appendChild(tipEl);
    }
    tipEl.textContent = str;
    tipEl.style.opacity = "1";
    const pad = 14, r = tipEl.getBoundingClientRect();
    let x = ev.clientX + pad, y = ev.clientY + pad;
    if (x + r.width > window.innerWidth - 8) x = ev.clientX - r.width - pad;
    if (y + r.height > window.innerHeight - 8) y = ev.clientY - r.height - pad;
    tipEl.style.left = Math.max(4, x) + "px";
    tipEl.style.top = Math.max(4, y) + "px";
  }
  function hideTip() { if (tipEl) tipEl.style.opacity = "0"; }
  document.addEventListener("pointermove", ev => {
    const t = ev.target && ev.target.closest ? ev.target.closest("[data-tip]") : null;
    if (t) showTip(ev, t.getAttribute("data-tip")); else hideTip();
  });
  document.addEventListener("pointerleave", hideTip);
  window.addEventListener("scroll", hideTip, true);
  function tip(node, str) { node.setAttribute("data-tip", str); return node; }

  /* ---------- Statistik ---------- */
  function quantile(sorted, p) {
    const pos = (sorted.length - 1) * p, lo = Math.floor(pos), hi = Math.ceil(pos);
    return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
  }
  function boxStats(values) {
    const s = values.slice().sort((a, b) => a - b);
    const q1 = quantile(s, 0.25), med = quantile(s, 0.5), q3 = quantile(s, 0.75), iqr = q3 - q1;
    const lowF = q1 - 1.5 * iqr, highF = q3 + 1.5 * iqr;
    let lo = s[0], hi = s[s.length - 1];
    for (const v of s) { if (v >= lowF) { lo = v; break; } }
    for (let i = s.length - 1; i >= 0; i--) { if (s[i] <= highF) { hi = s[i]; break; } }
    return { q1: q1, med: med, q3: q3, lo: lo, hi: hi };
  }
  function labelTop(items, maxN, minVal, minRatio) {
    const out = [];
    items.slice().sort((a, b) => b.f - a.f).forEach(o => {
      if (out.length >= maxN) return;
      if (o.f < minVal) return;
      if (out.length && out[out.length - 1].f / o.f < minRatio) return;
      out.push(o);
    });
    return out;
  }

  /* ---------- 1. Laufzeit / Speicher je Benchmark (kleine Vielfache) ---------- */
  function smallMultiples(host, data, metric) {
    const isTime = metric === "time";
    const group = hostGroup(host);
    const M = data[metric], vs = filterGroup(data.variants, group);
    if (!vs.length) { host.textContent = TXT("Keine Varianten in dieser Gruppe","No variants in this group"); return; }
    const all = [];
    for (const v of vs) for (const b of BENCH) all.push(M[v][b]);
    const lo = Math.min.apply(null, all), hi = Math.max.apply(null, all);
    const d0 = lo * 0.55, d1 = hi * 2.9;
    const W = 1500, cols = 3, rows = Math.ceil(BENCH.length / cols);
    const marginL = 96, marginR = 26, gapX = 96, panelTop = 38, panelH = 230, gapY = 16;
    const H = panelTop + rows * (panelH + gapY) + 8;
    const svg = svgRoot(host, W, H, (isTime ? TXT("Laufzeit", "Runtime") : TXT("Peak RSS","Peak RSS")) + TXT(" je Benchmark – "," per benchmark – ") + groupLabel(group));
    text(svg, W / 2, 24, (isTime ? TXT("Laufzeit je Benchmark", "Runtime per benchmark") : TXT("Peak RSS je Benchmark", "Peak RSS per benchmark")) + TXT(" (Ø aus 5 Läufen) – "," (Ø of 5 runs) – ") + groupLabel(group),
         { "text-anchor": "middle", "font-size": 19, "font-weight": 700, fill: "#1b2733" });
    const panelW = (W - marginL - marginR - gapX * (cols - 1)) / cols;
    let ticks = LOG_TICKS.filter(t => t >= lo && t <= hi);
    if (ticks.length < 3) ticks = LOG_TICKS.filter(t => t >= d0 && t <= d1);
    BENCH.forEach((b, idx) => {
      const col = idx % cols, row = Math.floor(idx / cols);
      const px = marginL + col * (panelW + gapX);
      const py = panelTop + row * (panelH + gapY);
      const g = el("g", null, svg);
      text(g, px, py + 14, b, { "font-size": 15, "font-weight": 700, fill: "#1b2733" });
      const top = py + 28, bottom = py + panelH - 24;
      const x = logScale(d0, d1, px, px + panelW - 8);
      const rowH = (bottom - top) / vs.length;
      ticks.forEach(t => {
        const tx = x(t);
        el("line", { x1: tx, x2: tx, y1: top, y2: bottom, stroke: "#e1e5ea", "stroke-width": 1 }, g);
        text(g, tx, bottom + 14, tickStr(t), { "text-anchor": "middle", "font-size": 10.5, fill: "#5d6d7e" });
      });
      vs.forEach((v, i) => {
        const val = M[v][b];
        const cy = top + (i + 0.5) * rowH;
        const bh = rowH * 0.72;
        const x0 = x(d0), x1 = x(val);
        text(g, px - 8, cy, shortLab(v), { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11, fill: "#1b2733" });
        const rect = el("rect", { x: x0, y: cy - bh / 2, width: Math.max(x1 - x0, 0.5), height: bh,
                                  fill: COLORS[v], stroke: "#454545", "stroke-width": 0.6 }, g);
        tip(rect, b + " – " + lab(v) + "\n" + (isTime ? TXT("Laufzeit", "Runtime") : TXT("Peak RSS","Peak RSS")) + ": " +
            g4(val, 4) + (isTime ? " s" : " MiB"));
        const ciMap = data.ci95 ? data.ci95[metric] : null;
        if (ciMap && ciMap[v] && ciMap[v][b] > 0) {
          const half = ciMap[v][b];
          const xl = x(val - half), xh = x(val + half);
          el("line", { x1: xl, x2: xh, y1: cy, y2: cy, stroke: "#222", "stroke-width": 1.1 }, g);
          [xl, xh].forEach(xx => el("line", { x1: xx, x2: xx, y1: cy - bh * 0.32, y2: cy + bh * 0.32,
                                              stroke: "#222", "stroke-width": 1.1 }, g));
        }
        text(g, x1 + 4, cy, g4(val, 4), { "dominant-baseline": "middle", "font-size": 10.5, fill: "#1b2733" });
      });
      el("line", { x1: px, x2: px + panelW - 8, y1: bottom, y2: bottom, stroke: "#8a97a6", "stroke-width": 1 }, g);
      text(g, px + panelW - 8, bottom + 27, isTime ? "Sekunden (log)" : "MiB (log)",
           { "text-anchor": "end", "font-size": 10, fill: "#5d6d7e" });
    });
  }

  /* ---------- 2. Summen (Laufzeit / Speicher) ---------- */
  function sums(host, data) {
    const group = hostGroup(host);
    const vs = filterGroup(data.variants, group);
    if (!vs.length) { host.textContent = TXT("Keine Varianten in dieser Gruppe","No variants in this group"); return; }
    const W = 1100, rowH = 30, top = 42, bottom = 28;
    const H = top + vs.length * rowH + bottom;
    const svg = svgRoot(host, W, H, TXT("Summen der Laufzeiten und des Speichers – ","Sums of runtimes and memory – ") + groupLabel(group));
    const sum = (metric, v) => BENCH.reduce((a, b) => a + data[metric][v][b], 0);
    const panels = [
      { title: TXT("Summe Ø-Laufzeit [s] – ","Sum Ø runtime [s] – ") + groupShort(group), unit: "s", isTime: true,
        values: vs.map(v => ({ v: v, val: sum("time", v) })), fmt: x => x.toFixed(3) },
      { title: TXT("Summe Ø-Peak-RSS [MiB] – ","Sum Ø peak RSS [MiB] – ") + groupShort(group), unit: "MiB", isTime: false,
        values: vs.map(v => ({ v: v, val: sum("rss", v) })), fmt: x => x.toFixed(1) }
    ];
    panels.forEach((p, pi) => {
      const ox = pi * 565, plotL = ox + 160, plotW = 317, g = el("g", null, svg);
      const sumsLabel = v => ({ python_jit: "Python (JIT)", python_opt: "Python opt (JIT)",
                                javascript: "JavaScript (Node.js)", javascript_opt: "JavaScript opt (Node.js)" }[v] || lab(v));
      text(g, plotL, 22, p.title, { "font-size": 16, "font-weight": 700, fill: "#1b2733" });
      const maxVal = Math.max.apply(null, p.values.map(o => o.val));
      const minVal = Math.min.apply(null, p.values.map(o => o.val));
      // Bei sehr großer Spanne (z. B. Python gegen die schnellen Sprachen) logarithmische Achse.
      const useLog = maxVal / minVal >= 25;
      const d0 = minVal * 0.5, d1 = maxVal * 2.3;
      const x = useLog ? logScale(d0, d1, plotL, plotL + plotW) : linScale(0, maxVal, plotL, plotL + plotW);
      const y0 = top, y1 = top + vs.length * rowH;
      let ticks;
      if (useLog) {
        ticks = LOG_TICKS.filter(t => t >= minVal && t <= maxVal);
      } else {
        const step = niceStep(maxVal, 4);
        ticks = [];
        for (let t = 0; t <= maxVal * 1.0001; t += step) ticks.push(t);
      }
      ticks.forEach(t => {
        const tx = x(t);
        el("line", { x1: tx, x2: tx, y1: y0 - 6, y2: y1, stroke: "#e1e5ea", "stroke-width": 1 }, g);
        const lab = useLog ? tickStr(t) : (p.isTime ? tickStr(t) : String(Math.round(t)));
        text(g, tx, y1 + 15, lab, { "text-anchor": "middle", "font-size": 10.5, fill: "#5d6d7e" });
      });
      text(g, plotL + plotW, y1 + 27, p.unit + (useLog ? " (log)" : ""),
           { "text-anchor": "end", "font-size": 10, fill: "#5d6d7e" });
      p.values.slice().sort((a, b) => a.val - b.val).forEach((o, i) => {
        const cy = y0 + (i + 0.5) * rowH, bh = rowH * 0.7;
        text(g, plotL - 8, cy, sumsLabel(o.v), { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11, fill: "#1b2733" });
        const rect = el("rect", { x: plotL, y: cy - bh / 2, width: Math.max(x(o.val) - plotL, 0.5), height: bh,
                                  fill: COLORS[o.v], stroke: "#454545", "stroke-width": 0.6 }, g);
        tip(rect, sumsLabel(o.v) + "\n" + p.title + ": " + p.fmt(o.val) + " " + p.unit);
        text(g, x(o.val) + 4, cy, p.fmt(o.val), { "dominant-baseline": "middle", "font-size": 11, fill: "#1b2733" });
      });
      el("line", { x1: plotL, x2: plotL + plotW, y1: y1, y2: y1, stroke: "#8a97a6", "stroke-width": 1 }, g);
    });
  }

  /* ---------- 3. Boxplot einer Messreihe (horizontal) ---------- */
  function seriesBoxplot(host, data, title) {
    const group = hostGroup(host);
    const vs = filterGroup(data.variants, group);
    if (!vs.length) { host.textContent = TXT("Keine Varianten in dieser Gruppe","No variants in this group"); return; }
    title = title + " – " + groupLabel(group);
    const W = 1100, rowH = 42, top = 40, bottom = 54, left = 134, right = 28;
    const H = top + vs.length * rowH + bottom;
    const svg = svgRoot(host, W, H, title);
    const minByBench = {};
    BENCH.forEach(b => { minByBench[b] = Math.min.apply(null, vs.map(w => data.time[w][b])); });
    const factors = {};
    vs.forEach(v => { factors[v] = BENCH.map(b => ({ b: b, f: data.time[v][b] / minByBench[b] })); });
    const allF = [].concat.apply([], vs.map(v => factors[v].map(o => o.f)));
    const lo = Math.min.apply(null, allF), hi = Math.max.apply(null, allF);
    const d0 = lo * 0.9, d1 = hi * 1.7;
    const x = logScale(d0, d1, left, W - right);
    text(svg, left, 24, title, { "font-size": 17, "font-weight": 700, fill: "#1b2733" });
    const cand = [1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024];
    let ticks = [];
    for (const t of cand) {
      if (t < d0 || t > d1) continue;
      if (!ticks.length || t >= ticks[ticks.length - 1] * 1.4) ticks.push(t);
    }
    ticks.forEach(t => {
      const tx = x(t);
      el("line", { x1: tx, x2: tx, y1: top, y2: top + vs.length * rowH, stroke: "#e1e5ea", "stroke-width": 1 }, svg);
      text(svg, tx, top + vs.length * rowH + 18, tickStr(t) + "×", { "text-anchor": "middle", "font-size": 11, fill: "#5d6d7e" });
    });
    vs.forEach((v, i) => {
      const cy = top + (i + 0.5) * rowH;
      const vals = factors[v].slice().sort((a, b) => a.f - b.f);
      const st = boxStats(factors[v].map(o => o.f));
      el("line", { x1: x(st.lo), x2: x(st.hi), y1: cy, y2: cy, stroke: "#333", "stroke-width": 1.4 }, svg);
      [st.lo, st.hi].forEach(q => el("line", { x1: x(q), x2: x(q), y1: cy - 7, y2: cy + 7, stroke: "#333", "stroke-width": 1.4 }, svg));
      const rect = el("rect", { x: x(st.q1), y: cy - 14, width: Math.max(x(st.q3) - x(st.q1), 1), height: 28,
                                fill: COLORS[v], "fill-opacity": 0.8, stroke: "#333", "stroke-width": 0.9 }, svg);
      tip(rect, lab(v) + "\nQ1 " + st.q1.toFixed(2) + "× · Median " + st.med.toFixed(2) + "× · Q3 " + st.q3.toFixed(2) + "×");
      el("line", { x1: x(st.med), x2: x(st.med), y1: cy - 14, y2: cy + 14, stroke: "#111", "stroke-width": 2.2 }, svg);
      text(svg, left - 10, cy, lab(v), { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11.5, fill: "#1b2733" });
      let prev = null, slot = 0;
      const labelled = labelTop(vals, 3, 1.5, 1.42);
      const labelledSet = new Set(labelled.map(o => o.b));
      vals.forEach(o => {
        if (prev !== null && Math.abs(o.f - prev) / o.f < 0.03) slot = (slot + 1) % 5; else slot = 0;
        prev = o.f;
        const px = x(o.f), py = cy + (slot - 2) * 1.4;
        const c = el("circle", { cx: px, cy: py, r: 3.4, fill: "#222", stroke: "#fff", "stroke-width": 0.6 }, svg);
        tip(c, o.b + " – " + lab(v) + TXT("\nFaktor ","\nFactor ") + o.f.toFixed(2) + "×");
        if (labelledSet.has(o.b)) text(svg, px + 6, cy, o.b, { "font-size": 10, fill: "#1b2733" });
      });
    });
    text(svg, W / 2, H - 10, TXT("Laufzeitfaktor zur schnellsten Variante dieser Gruppe (logarithmisch)","Runtime factor relative to the fastest variant in this group (logarithmic)"),
         { "text-anchor": "middle", "font-size": 11.5, fill: "#1b2733" });
  }

  /* ---------- 4. Entwicklung über alle Messreihen (Linien) ---------- */
  function development(host, data, metric) {
    const isTime = metric === "time";
    const group = hostGroup(host);
    const groupVars = filterGroup(VARIANTS, group);
    const refv = host.getAttribute("data-include-ref");
    if (refv && group === "runtime" && groupVars.indexOf(refv) < 0 && VARIANTS.indexOf(refv) >= 0) groupVars.push(refv);
    const labelFor = v => (v === refv && group === "runtime" ? lab(v) + TXT(" (Referenz)"," (reference)") : lab(v));
    const series = data.series;
    const W = 1100, H = 590, L = 66, R = 26, T = 42, B = 150;
    const svg = svgRoot(host, W, H, (isTime ? TXT("Summe der Laufzeiten","Sum of runtimes") : TXT("Summe des Speichers","Sum of memory")) + TXT(" über alle Messreihen – "," across all measurement series – ") + groupLabel(group));
    const ptsByVariant = {}, values = [];
    groupVars.forEach(v => {
      const pts = [];
      series.forEach(s => {
        const svars = s.measuredVariants || s.variants;
        if (svars.indexOf(v) >= 0) {
          const val = BENCH.reduce((a, b) => a + s[metric][v][b], 0);
          pts.push({ num: s.num, val: val, series: s });
          values.push(val);
        }
      });
      if (pts.length) ptsByVariant[v] = pts;
    });
    if (!values.length) { host.textContent = TXT("Keine Varianten in dieser Gruppe","No variants in this group"); return; }
    const lo = Math.min.apply(null, values), hi = Math.max.apply(null, values);
    const useLog = true;
    let y, yTicks;
    if (useLog) {
      // Logarithmische y-Achse: feinere Abstufung bei kleinen Summen, groessere Spruenge oben.
      const d0 = lo * 0.78;
      let d1 = hi * 1.18;
      const nextTick = LOG_TICKS.find(t => t > hi);
      if (nextTick && nextTick * 1.02 > d1) d1 = nextTick * 1.02;
      y = logScale(d0, d1, H - B, T);
      yTicks = LOG_TICKS.filter(t => t >= d0 && t <= d1);
      if (yTicks.length < 3) yTicks = LOG_TICKS.filter(t => t >= lo * 0.5 && t <= hi * 2);
    } else {
      const ymax = hi * 1.06;
      y = linScale(0, ymax, H - B, T);
      const step = niceStep(ymax, 5);
      yTicks = [];
      for (let t = 0; t <= ymax; t += step) yTicks.push(t);
    }
    const xs = n => L + (n - 1) / (series.length - 1) * (W - L - R);
    yTicks.forEach(t => {
      const ty = y(t);
      el("line", { x1: L, x2: W - R, y1: ty, y2: ty, stroke: "#e1e5ea", "stroke-width": 1 }, svg);
      const lab = stepLabel(t);
      text(svg, L - 8, ty, lab,
           { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11, fill: "#5d6d7e" });
    });
    text(svg, W / 2, 24, (isTime ? TXT("Summe der Ø-Laufzeiten über alle Messreihen","Sum of Ø runtimes across all measurement series") : TXT("Summe des Ø-Peak-RSS über alle Messreihen","Sum of Ø peak RSS across all measurement series")) + " – " + groupLabel(group),
         { "text-anchor": "middle", "font-size": 18, "font-weight": 700, fill: "#1b2733" });
    text(svg, 16, (T + H - B) / 2, isTime ? TXT("Sekunden (Summe, logarithmisch)","Seconds (sum, logarithmic)") : TXT("MiB (Summe, logarithmisch)","MiB (sum, logarithmic)"),
         { "text-anchor": "middle", "font-size": 11.5, fill: "#1b2733", transform: "rotate(-90 16 " + ((T + H - B) / 2) + ")" });
    series.forEach(s => {
      const tx = xs(s.num);
      text(svg, tx, H - B + 18, s.num + " " + (SITE_EN ? (s.shortEn || s.short) : s.short),
           { "text-anchor": "end", "font-size": 10.5, fill: "#1b2733", transform: "rotate(-32 " + tx + " " + (H - B + 18) + ")" });
      el("line", { x1: tx, x2: tx, y1: H - B, y2: H - B + 4, stroke: "#8a97a6", "stroke-width": 1 }, svg);
    });
    el("line", { x1: L, x2: W - R, y1: H - B, y2: H - B, stroke: "#8a97a6", "stroke-width": 1 }, svg);
    const groups = {};
    groupVars.forEach(v => {
      if (!ptsByVariant[v]) return;
      const g = el("g", null, svg);
      groups[v] = g;
      const pts = ptsByVariant[v];
      const d = pts.map((p, i) => (i ? "L" : "M") + xs(p.num).toFixed(1) + "," + y(p.val).toFixed(1)).join(" ");
      el("path", { d: d, fill: "none", stroke: COLORS[v], "stroke-width": 2.2,
                   "stroke-dasharray": ORIGINALS.has(v) ? "6 4" : null, "stroke-linejoin": "round", "stroke-linecap": "round" }, g);
      pts.forEach(p => {
        const c = el("circle", { cx: xs(p.num), cy: y(p.val), r: 4.6, fill: COLORS[v], stroke: "#333", "stroke-width": 0.7 }, g);
        tip(c, labelFor(v) + TXT(" – Messreihe "," – measurement series ") + p.num + ": " + (SITE_EN ? (p.series.titleEn || p.series.title) : p.series.title) + "\n" +
            (isTime ? TXT("Summe Ø-Laufzeit","Sum Ø runtime") : TXT("Summe Ø-Peak-RSS","Sum Ø peak RSS")) + ": " + g4(p.val, 4) + (isTime ? " s" : " MiB"));
      });
    });
    // Legende (anklickbar zum Ein-/Ausblenden)
    const items = groupVars.filter(v => groups[v]);
    const cols = 4, colW = 250, legX0 = (W - cols * colW) / 2 + 14, legY0 = H - 76, legRow = 22;
    items.forEach((v, i) => {
      const lg = el("g", { cursor: "pointer" }, svg);
      const cx = legX0 + (i % cols) * colW, cy = legY0 + Math.floor(i / cols) * legRow;
      el("line", { x1: cx, x2: cx + 28, y1: cy, y2: cy, stroke: COLORS[v], "stroke-width": 2.6,
                   "stroke-dasharray": ORIGINALS.has(v) ? "5 3" : null }, lg);
      el("circle", { cx: cx + 14, cy: cy, r: 4, fill: COLORS[v], stroke: "#333", "stroke-width": 0.6 }, lg);
      text(lg, cx + 36, cy, labelFor(v), { "dominant-baseline": "middle", "font-size": 11.5, fill: "#1b2733" });
      let on = true;
      lg.addEventListener("click", () => {
        on = !on;
        groups[v].style.display = on ? "" : "none";
        lg.style.opacity = on ? "1" : "0.35";
      });
    });
  }

  /* ---------- 5. Boxplot unoptimiert / optimiert (vertikal, getrennte Bezüge) ---------- */
  function finalBoxplot(host, data, which) {
    const cfgAllRaw = which === "best" ? S.bestBoxplot : S.boxplots[which];
    const cfgAll = SITE_EN ? Object.assign({}, cfgAllRaw, { title: cfgAllRaw.titleEn || cfgAllRaw.title, ylabel: cfgAllRaw.ylabelEn || cfgAllRaw.ylabel, labels: cfgAllRaw.labelsEn || cfgAllRaw.labels, names: cfgAllRaw.namesEn || cfgAllRaw.names, choice: cfgAllRaw.choiceEn || cfgAllRaw.choice }) : cfgAllRaw;
    const group = hostGroup(host);
    const versions = filterGroup(cfgAll.versions, group);
    const refv = host.getAttribute("data-include-ref");
    if (refv === "goose" && group === "runtime" && versions.indexOf("goose_ref") < 0) versions.push("goose_ref");
    if (!versions.length) { host.textContent = TXT("Keine Varianten in dieser Gruppe","No variants in this group"); return; }
    const W = 920, H = 625, L = 76, R = 28, T = 46, B = 78;
    const title = cfgAll.title + " – " + groupLabel(group) + (refv === "goose" && group === "runtime" ? TXT(" + Goose (Referenz)"," + Goose (reference)") : "");
    const svg = svgRoot(host, W, H, title);
    const nameOf = v => v === "goose_ref" ? lab("goose") + TXT(" (Referenz)"," (reference)") : (cfgAll.names ? cfgAll.names[cfgAll.versions.indexOf(v)] : lab(v));
    const colorOf = v => v === "goose_ref" ? COLORS["goose"] : (cfgAll.colors ? cfgAll.colors[cfgAll.versions.indexOf(v)] : COLORS[v]);
    const labelOf = v => v === "goose_ref" ? TXT("Goose\nReferenz", "Goose\nreference") : cfgAll.labels[cfgAll.versions.indexOf(v)];
    const pickOf = v => v === "goose_ref" ? null : (cfgAll.choice ? cfgAll.choice[v] : null);
    const timeOf = v => (v === "blood_orig" ? S.bloodOriginal.time : v === "goose_ref" ? data.time["goose"] : data.time[v]);
    const baseVars = (group === "runtime" ? RUNTIME_UNOPT : NATIVE_UNOPT).filter(v => timeOf(v));
    const baseFor = b => {
      if (baseVars.length) return Math.min.apply(null, baseVars.map(w => timeOf(w)[b]));
      return Math.min.apply(null, versions.map(w => timeOf(w)[b]));
    };
    const vals = {};
    versions.forEach(v => {
      if (v === "goose_ref") {
        vals[v] = BENCH.map(b => timeOf(v)[b] / baseFor(b));
      } else if (which === "unoptimized") {
        const bmin = b => Math.min.apply(null, versions.filter(w => w !== "goose_ref").map(w => timeOf(w)[b]));
        vals[v] = BENCH.map(b => timeOf(v)[b] / bmin(b));
      } else if (which === "optimized") {
        vals[v] = BENCH.map(b => timeOf(v)[b] / baseFor(b));
      } else {
        const pair = BEST_PAIRS[v];
        vals[v] = BENCH.map(b => {
          let best = timeOf(pair[0])[b];
          if (timeOf(pair[1]) && timeOf(pair[1])[b] < best) best = timeOf(pair[1])[b];
          return best / baseFor(b);
        });
      }
    });
    const allF = [].concat.apply([], versions.map(v => vals[v]));
    const lo = Math.min.apply(null, allF), hi = Math.max.apply(null, allF);
    let ticks = (cfgAll.ticks || []).filter(t => t >= lo * 0.75 && t <= hi * 1.25);
    if (ticks.length < 2) ticks = [lo, hi];
    const y = logScale(Math.min(lo * 0.92, ticks[0] * 0.92), Math.max(hi * 1.08, ticks[ticks.length - 1] * 1.08), H - B, T);
    text(svg, W / 2, 24, title, { "text-anchor": "middle", "font-size": 16, "font-weight": 700, fill: "#1b2733" });
    ticks.forEach(t => {
      const ty = y(t);
      el("line", { x1: L, x2: W - R, y1: ty, y2: ty, stroke: "#e1e5ea", "stroke-width": 1 }, svg);
      text(svg, L - 8, ty, tickStr(t) + "×", { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11, fill: "#5d6d7e" });
    });
    text(svg, 16, (T + H - B) / 2, cfgAll.ylabel,
         { "text-anchor": "middle", "font-size": 11.5, fill: "#1b2733", transform: "rotate(-90 16 " + ((T + H - B) / 2) + ")" });
    el("line", { x1: L, x2: W - R, y1: H - B, y2: H - B, stroke: "#8a97a6", "stroke-width": 1 }, svg);
    const step = (W - L - R) / versions.length, boxW = step * 0.46;
    versions.forEach((v, i) => {
      const cx = L + step * (i + 0.5);
      const f = vals[v];
      const st = boxStats(f);
      el("line", { x1: cx, x2: cx, y1: y(st.lo), y2: y(st.hi), stroke: "#333", "stroke-width": 1.3 }, svg);
      [st.lo, st.hi].forEach(q => el("line", { x1: cx - boxW / 4, x2: cx + boxW / 4, y1: y(q), y2: y(q), stroke: "#333", "stroke-width": 1.3 }, svg));
      const rect = el("rect", { x: cx - boxW / 2, y: y(st.q3), width: boxW, height: Math.max(y(st.q1) - y(st.q3), 1),
                                fill: colorOf(v), "fill-opacity": 0.8, stroke: "#333", "stroke-width": 0.9 }, svg);
      tip(rect, nameOf(v) + "\nQ1 " + st.q1.toFixed(2) + "× · Median " + st.med.toFixed(2) + "× · Q3 " + st.q3.toFixed(2) + "×");
      el("line", { x1: cx - boxW / 2, x2: cx + boxW / 2, y1: y(st.med), y2: y(st.med), stroke: "#111", "stroke-width": 2.2 }, svg);
      const sorted = BENCH.map((b, k) => ({ b: b, f: f[k] })).sort((a, b) => a.f - b.f);
      const pxByBench = {};
      let prev = null, slot = 0;
      sorted.forEach(o => {
        if (prev !== null && Math.abs(o.f - prev) / o.f < 0.025) slot = (slot + 1) % 6; else slot = 0;
        prev = o.f;
        const px = cx - 0.19 * boxW + 0.076 * boxW * slot;
        pxByBench[o.b] = px;
        const c = el("circle", { cx: px, cy: y(o.f), r: 3.6, fill: "#222", stroke: "#fff", "stroke-width": 0.6 }, svg);
        const pk = pickOf(v);
        const extra = pk ? TXT("\\nGewählt: ","\nSelected: ") + pk[o.b] : "";
        tip(c, o.b + " – " + nameOf(v) + TXT("\nFaktor ","\nFactor ") + o.f.toFixed(2) + "×" + extra);
      });
      let lastLab = null, lastDy = null;
      BENCH.map((b, k) => ({ b: b, f: f[k] })).sort((a, b) => a.f - b.f).forEach(o => {
        if (o.f >= 10.0) {
          let dy;
          if (lastLab !== null && o.f / lastLab < 1.035) dy = lastDy + 11; else dy = -4;
          lastLab = o.f; lastDy = dy;
          text(svg, pxByBench[o.b] + 7, y(o.f), o.b,
               { "font-size": 10, fill: "#1b2733", "dominant-baseline": "middle", transform: "translate(0 " + dy + ")" });
        }
      });
      multiText(svg, cx, H - B + 24, labelOf(v) + "\nMedian " + st.med.toFixed(2) + "×",
                { "text-anchor": "middle", "font-size": 12, fill: "#1b2733" }, 16);
    });
  }

  /* ---------- 6. Codezeilen je Lösung (Heatmap) ---------- */
  function heatColor(t) {
    const stops = [[238, 244, 251], [189, 215, 238], [107, 165, 217], [38, 105, 173], [15, 60, 110]];
    const p = Math.max(0, Math.min(1, t)) * (stops.length - 1);
    const i = Math.min(stops.length - 2, Math.floor(p)), f = p - i;
    const a = stops[i], b = stops[i + 1];
    return "rgb(" + [0, 1, 2].map(k => Math.round(a[k] + (b[k] - a[k]) * f)).join(",") + ")";
  }
  function codeLines(host, data) {
    const vs = data.variants;
    const lines = data.codeLines || (S.series[S.series.length - 1].codeLines);
    const W = 1180, left = 140, right = 24, top = 140, cellH = 34, sumH = 38;
    const cellW = (W - left - right) / vs.length;
    const sumY = top + BENCH.length * cellH + 16;
    const H = sumY + sumH + 70;
    const svg = svgRoot(host, W, H, TXT("Codezeilen je Lösung (ohne Leerzeilen)","Lines of code per solution (excluding blank lines)"));
    const maxVal = Math.max.apply(null, [].concat.apply([], BENCH.map(b => vs.map(v => lines[v][b]))));
    const totals = {};
    vs.forEach(v => { totals[v] = BENCH.reduce((a, b) => a + lines[v][b], 0); });
    const maxTot = Math.max.apply(null, vs.map(v => totals[v]));

    text(svg, W / 2, 26, TXT("Codezeilen je Lösung (ohne Leerzeilen)","Lines of code per solution (excluding blank lines)"),
         { "text-anchor": "middle", "font-size": 19, "font-weight": 700, fill: "#1b2733" });
    text(svg, W / 2, 46, TXT("Nicht-leere Zeilen der Programmquelle je Benchmark und Variante; Summe je Variante unten","Non-empty lines of program source per benchmark and variant; sum per variant below"),
         { "text-anchor": "middle", "font-size": 11.5, fill: "#5d6d7e" });

    // Farbskala
    const defs = el("defs", null, svg);
    const grad = el("linearGradient", { id: "cl-gradient", x1: "0", x2: "1", y1: "0", y2: "0" }, defs);
    [0, 0.25, 0.5, 0.75, 1].forEach(t => el("stop", { offset: (t * 100) + "%", "stop-color": heatColor(t) }, grad));

    // Spaltenbeschriftungen (schräg)
    vs.forEach((v, j) => {
      const cx = left + (j + 0.5) * cellW;
      const lx = cx - cellW * 0.32, ly = top - 8;
      text(svg, lx, ly, shortLab(v), {
        "text-anchor": "start", "font-size": 11, fill: "#1b2733",
        transform: "rotate(-40 " + lx + " " + ly + ")"
      });
    });

    // Zeilen Benchmark x Variante
    BENCH.forEach((b, i) => {
      const y = top + i * cellH;
      text(svg, left - 10, y + cellH / 2, b, {
        "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11.5, fill: "#1b2733"
      });
      vs.forEach((v, j) => {
        const val = lines[v][b];
        const t = val / maxVal;
        const x = left + j * cellW;
        const rect = el("rect", {
          x: x + 0.8, y: y + 0.8, width: cellW - 1.6, height: cellH - 1.6,
          fill: heatColor(t), stroke: "#ffffff", "stroke-width": 1
        }, svg);
        tip(rect, b + " – " + lab(v) + TXT("\nCodezeilen (ohne Leerzeilen): ","\nLines of code (excluding blank lines): ") + val);
        text(svg, x + cellW / 2, y + cellH / 2 + 4, String(val), {
          "text-anchor": "middle", "font-size": 10.5,
          fill: t > 0.55 ? "#ffffff" : "#1b2733"
        });
      });
    });

    // Summenzeile
    el("line", { x1: left, x2: W - right, y1: sumY - 8, y2: sumY - 8, stroke: "#8a97a6", "stroke-width": 1 }, svg);
    text(svg, left - 10, sumY + sumH / 2, TXT("Summe","Sum"), {
      "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11.5, "font-weight": 700, fill: "#1b2733"
    });
    vs.forEach((v, j) => {
      const val = totals[v];
      const t = val / maxTot;
      const x = left + j * cellW;
      const rect = el("rect", {
        x: x + 0.8, y: sumY + 0.8, width: cellW - 1.6, height: sumH - 1.6,
        fill: heatColor(t * 0.8), stroke: "#ffffff", "stroke-width": 1
      }, svg);
      tip(rect, lab(v) + TXT("\nCodezeilen gesamt (ohne Leerzeilen): ","\nTotal lines of code (excluding blank lines): ") + val);
      text(svg, x + cellW / 2, sumY + sumH / 2 + 4, String(val), {
        "text-anchor": "middle", "font-size": 11, "font-weight": 700,
        fill: t * 0.8 > 0.55 ? "#ffffff" : "#1b2733"
      });
    });

    // Legende Farbskala
    const lx = left, ly = H - 42;
    text(svg, lx, ly - 8, TXT("Farbskala: Codezeilen je Benchmark (0 bis ","Color scale: lines of code per benchmark (0 to ") + maxVal + ")",
         { "font-size": 11, fill: "#5d6d7e" });
    el("rect", { x: lx, y: ly, width: 260, height: 10, fill: "url(#cl-gradient)", stroke: "#b6c2cf", "stroke-width": 0.6 }, svg);
    text(svg, lx, ly + 24, "0", { "font-size": 10.5, fill: "#5d6d7e" });
    text(svg, lx + 260, ly + 24, String(maxVal), { "text-anchor": "end", "font-size": 10.5, fill: "#5d6d7e" });
    text(svg, lx + 300, ly + 9, TXT("Summenzeile: eigene Skala (0 bis ","Total row: separate scale (0 to ") + maxTot + TXT("; dunkler = mehr Zeilen insgesamt)","; darker = more lines overall)"),
         { "font-size": 10.5, fill: "#5d6d7e" });
  }

  /* ---------- 7. Einzelwerte (Streudiagramm) ---------- */
  function runScatter(host, data, benchmark, metric) {
    const rawKey = metric === "rss" ? "rssRaw" : "timingsRaw";
    const raw = data[rawKey];
    const group = hostGroup(host);
    const vs = filterGroup(data.variants, group);
    if (!vs.length) { host.textContent = TXT("Keine Varianten in dieser Gruppe","No variants in this group"); return; }
    if (!raw || !raw[vs[0]] || !raw[vs[0]][benchmark]) { host.textContent = TXT("Keine Einzelwerte verfügbar","No individual values available"); return; }
    const all = [];
    for (const v of vs) (raw[v][benchmark] || []).forEach(x => all.push(x));
    if (!all.length) { host.textContent = TXT("Keine Einzelwerte","No individual values"); return; }
    const lo = Math.min.apply(null, all), hi = Math.max.apply(null, all);
    const d0 = lo * 0.8, d1 = hi * 1.25;
    const W = 1250, left = 130, right = 30, top = 40, rowH = 30;
    const H = top + vs.length * rowH + 54;
    const svg = svgRoot(host, W, H, TXT("Einzelwerte ","Individual values ") + benchmark);
    text(svg, W / 2, 23, TXT("Einzelwerte ","Individual values ") + benchmark + " – " + groupLabel(group) + " – " + (metric === "rss" ? "Peak RSS/PSS [MiB]" : TXT("Laufzeit [s]","Runtime [s]")) + " (log)",
         { "text-anchor": "middle", "font-size": 17, "font-weight": 700, fill: "#1b2733" });
    const x = logScale(Math.max(d0, 1e-6), d1, left, W - right);
    let ticks = LOG_TICKS.filter(t => t >= d0 && t <= d1);
    if (ticks.length < 3) ticks = LOG_TICKS.filter(t => t >= d0 / 5 && t <= d1 * 5);
    ticks.forEach(t => {
      const tx = x(t);
      el("line", { x1: tx, x2: tx, y1: top, y2: H - 40, stroke: "#e1e5ea", "stroke-width": 1 }, svg);
      text(svg, tx, H - 22, tickStr(t), { "text-anchor": "middle", "font-size": 10.5, fill: "#5d6d7e" });
    });
    vs.forEach((v, i) => {
      const cy = top + i * rowH + rowH / 2;
      text(svg, left - 10, cy, shortLab(v), { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11, fill: "#1b2733" });
      const xs = raw[v][benchmark] || [];
      const mean = xs.reduce((a, b) => a + b, 0) / (xs.length || 1);
      el("line", { x1: x(mean), x2: x(mean), y1: cy - 8, y2: cy + 8, stroke: COLORS[v], "stroke-width": 2.2 }, svg);
      xs.forEach((val, k) => {
        const jitter = ((k % 5) - 2) * 1.6;
        const c = el("circle", { cx: x(val), cy: cy + jitter, r: 3.2, fill: COLORS[v],
                                 stroke: "#333", "stroke-width": 0.5, opacity: 0.85 }, svg);
        tip(c, lab(v) + TXT(" – Lauf "," – Run ") + (k + 1) + ": " + g4(val, 4) + (metric === "rss" ? " MiB" : " s"));
      });
    });
  }

  /* ---------- 8. Skalierung über Eingabegrößen ---------- */
  function scalingChart(host, metric) {
    const sc = S.scaling;
    if (!sc) { host.textContent = TXT("Keine Skalierungsdaten vorhanden","No scaling data available"); return; }
    const group = hostGroup(host);
    const benches = S.benchmarks;
    const vs = filterGroup(sc.variants, group);
    const refv = host.getAttribute("data-include-ref");
    if (refv && group === "runtime" && vs.indexOf(refv) < 0 && sc.variants.indexOf(refv) >= 0) vs.push(refv);
    if (!vs.length) { host.textContent = TXT("Keine Skalierungsdaten in dieser Gruppe","No scaling data in this group"); return; }
    const labelFor = v => (v === refv && group === "runtime" ? lab(v) + TXT(" (Referenz)"," (reference)") : lab(v));
    const defaults = group === "runtime" ? ["python_jit", "python_opt", "javascript", "javascript_opt", refv].filter(Boolean) :
      ["c_opt", "cpp_opt", "rust_opt", "blood", "goose", "goose_opt", "go_opt", "csharp_opt"];
    if (!host._active) host._active = new Set(defaults.filter(v => vs.indexOf(v) >= 0));
    const active = host._active;
    const isTime = metric !== "rss";
    const W = 1500, cols = 2, rows = Math.ceil(benches.length / cols);
    const marginL = 80, marginR = 24, gapX = 70, panelTop = 42, panelH = 240, gapY = 18;
    const H = panelTop + rows * (panelH + gapY) + 92;
    const svg = svgRoot(host, W, H, TXT("Skalierung über Eingabegrößen – ","Scaling across input sizes – ") + groupLabel(group));
    text(svg, W / 2, 23, (isTime ? TXT("Skalierung der Laufzeit","Runtime scaling") : TXT("Skalierung des Speichers","Memory scaling")) + TXT(" über Eingabegrößen – "," across input sizes – ") + groupLabel(group) + " (log-log)",
         { "text-anchor": "middle", "font-size": 18, "font-weight": 700, fill: "#1b2733" });
    const panelW = (W - marginL - marginR - gapX * (cols - 1)) / cols;
    const allVals = [];
    benches.forEach(b => {
      const bench = sc.benchmarks[b];
      if (!bench) return;
      bench.points.forEach(pt => vs.forEach(v => {
        if (!active.has(v)) return;
        const xs = isTime ? pt.timings[v] : pt.rss_kb[v];
        if (xs && xs.length) allVals.push((isTime ? xs : xs.map(x => x / 1024.0)).reduce((a, c) => a + c, 0) / xs.length);
      }));
    });
    if (!allVals.length) { host.textContent = TXT("Keine aktiven Varianten","No active variants"); return; }
    const lo = Math.min.apply(null, allVals), hi = Math.max.apply(null, allVals);
    benches.forEach((b, idx) => {
      const bench = sc.benchmarks[b];
      if (!bench) return;
      const col = idx % cols, row = Math.floor(idx / cols);
      const px = marginL + col * (panelW + gapX);
      const py = panelTop + row * (panelH + gapY);
      const g = el("g", null, svg);
      text(g, px, py + 14, b, { "font-size": 14.5, "font-weight": 700, fill: "#1b2733" });
      const sizes = bench.points.map(p => p.size);
      const slo = Math.min.apply(null, sizes), shi = Math.max.apply(null, sizes);
      const x = logScale(slo, shi, px, px + panelW - 10);
      const y = logScale(lo * 0.8, hi * 1.25, py + panelH - 28, py + 30);
      sizes.forEach(n => {
        const tx = x(n);
        el("line", { x1: tx, x2: tx, y1: py + 30, y2: py + panelH - 28, stroke: "#e1e5ea", "stroke-width": 1 }, g);
        text(g, tx, py + panelH - 12, String(n), { "text-anchor": "middle", "font-size": 9.5, fill: "#5d6d7e" });
      });
      vs.forEach(v => {
        if (!active.has(v)) return;
        const pts = [];
        bench.points.forEach(pt => {
          const xs = isTime ? pt.timings[v] : pt.rss_kb[v];
          if (!xs || !xs.length) return;
          const val = (isTime ? xs : xs.map(x => x / 1024.0)).reduce((a, c) => a + c, 0) / xs.length;
          pts.push({ n: pt.size, v: val });
        });
        if (!pts.length) return;
        const d = pts.map((p, i) => (i ? "L" : "M") + x(p.n).toFixed(1) + "," + y(p.v).toFixed(1)).join(" ");
        el("path", { d: d, fill: "none", stroke: COLORS[v], "stroke-width": 2 }, g);
        pts.forEach(p => {
          const c = el("circle", { cx: x(p.n), cy: y(p.v), r: 3.2, fill: COLORS[v], stroke: "#333", "stroke-width": 0.5 }, g);
          tip(c, b + " – " + labelFor(v) + TXT("\\ngröße ","\nsize ") + p.n + ": " + g4(p.v, 4) + (isTime ? " s" : " MiB"));
        });
      });
      el("line", { x1: px, x2: px + panelW - 10, y1: py + panelH - 28, y2: py + panelH - 28, stroke: "#8a97a6", "stroke-width": 1 }, g);
    });
    // Klickbare Legende
    const legY = H - 74, colsL = 5, colW = 280, legX0 = (W - colsL * colW) / 2;
    vs.forEach((v, i) => {
      const lg = el("g", { cursor: "pointer", opacity: active.has(v) ? 1 : 0.35 }, svg);
      const cx = legX0 + (i % colsL) * colW, cy = legY + Math.floor(i / colsL) * 22;
      el("line", { x1: cx, x2: cx + 24, y1: cy, y2: cy, stroke: COLORS[v], "stroke-width": 2.6 }, lg);
      text(lg, cx + 30, cy, labelFor(v), { "dominant-baseline": "middle", "font-size": 11, fill: "#1b2733" });
      lg.addEventListener("click", () => {
        if (active.has(v)) active.delete(v); else active.add(v);
        scalingChart(host, metric);
      });
    });
  }

  /* ---------- Erweiterte Diagramme (JS statt statischer SVG-Bilder) ---------- */
  function latestSeries() {
    return S.series && S.series.length ? S.series[S.series.length - 1] : null;
  }
  function hexToRgb(h) {
    h = String(h).replace("#", "");
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }
  function mixHex(a, b, t) {
    const A = hexToRgb(a), B = hexToRgb(b);
    const c = A.map((x, i) => Math.round(x + (B[i] - x) * Math.max(0, Math.min(1, t))));
    return "rgb(" + c[0] + "," + c[1] + "," + c[2] + ")";
  }
  const YLGN_STOPS = [[0, "#ffffe5"], [0.125, "#f7fcb9"], [0.25, "#d9f0a3"], [0.375, "#addd8e"],
                      [0.5, "#78c679"], [0.625, "#41ab5d"], [0.75, "#238443"], [0.875, "#006837"],
                      [1, "#004529"]];
  function ylgnColor(t) {
    t = Math.max(0, Math.min(1, t));
    for (let i = 1; i < YLGN_STOPS.length; i++) {
      if (t <= YLGN_STOPS[i][0]) {
        const a = YLGN_STOPS[i - 1], b = YLGN_STOPS[i];
        return mixHex(a[1], b[1], (t - a[0]) / ((b[0] - a[0]) || 1));
      }
    }
    return YLGN_STOPS[YLGN_STOPS.length - 1][1];
  }
  function logTicksFor(lo, hi) {
    const pool = [0.1, 0.2, 0.3, 0.5, 0.7, 1, 1.5, 2, 3, 5, 7, 10, 20, 30, 50, 70, 100, 200, 300, 500, 700, 1000];
    let ticks = pool.filter(t => t >= lo && t <= hi);
    if (ticks.length < 2) ticks = [lo, hi];
    if (ticks.every(t => t !== 1) && lo <= 1 && hi >= 1) ticks.push(1);
    ticks.sort((a, b) => a - b);
    return ticks;
  }

  /* ---------- Pareto: Laufzeit × Output-Tokens × Compilezeit ---------- */
  function paretoChart(host) {
    const ot = S.outputTokens && S.outputTokens.variants;
    const ct = S.compileTimes && S.compileTimes.variants;
    const ser = latestSeries();
    if (!ot || !ct || !ser) { host.textContent = TXT("Keine Pareto-Daten vorhanden","No Pareto data available"); return; }
    const pairs = [
      ["Rust", "rust_opt", "#f58518"], ["Blood", "blood", "#e45756"], ["C#", "csharp_opt", "#bcbd22"],
      ["C", "c_opt", "#7f9bb8"], ["C++", "cpp_opt", "#b279a2"], ["Go", "go_opt", "#54a24b"],
      ["Goose", "goose_opt", "#6a3d9a"], ["JavaScript", "javascript_opt", "#e0a83a"],
      ["Python", "python_opt", "#1f7a73"]
    ];
    const labelPos = {
      "Goose": [10150, 8.8, "left", "center"], "Go": [12600, 6.2, "center", "bottom"],
      "C#": [14750, 6.9, "center", "bottom"], "Rust": [16950, 5.3, "center", "bottom"],
      "Blood": [18600, 9.2, "right", "center"], "C": [19950, 2.15, "center", "center"],
      "C++": [21250, 5.6, "left", "center"], "JavaScript": [17100, 14.5, "left", "center"],
      "Python": [15700, 331.0, "left", "center"]
    };
    const rows = [];
    pairs.forEach(p => {
      const name = p[0], opt = p[1], color = p[2];
      if (!ot[opt] || !ser.time[opt] || !ct[opt]) return;
      const toks = ot[opt].total;
      const time = S.benchmarks.reduce((a, b) => a + (ser.time[opt][b] || 0), 0);
      const compile = ct[opt].median;
      rows.push({ name: name, opt: opt, tokens: toks, time: time, compile: compile, color: color });
    });
    if (!rows.length) { host.textContent = TXT("Keine Pareto-Daten vorhanden","No Pareto data available"); return; }
    const frontier = [];
    let bestTime = Infinity;
    rows.slice().sort((a, b) => a.tokens - b.tokens).forEach(r => {
      if (r.time < bestTime) { frontier.push(r); bestTime = r.time; }
    });
    const W = 1080, H = 660;
    const plotL = 88, plotR = W - 36, plotT = 76, plotB = H - 74;
    const x = linScale(9400, 22500, plotL, plotR);
    const y = logScale(1.75, 720, plotB, plotT);
    const svg = svgRoot(host, W, H, TXT("Pareto: Laufzeit × Output-Tokens × Compilezeit","Pareto: runtime × output tokens × compile time"));
    text(svg, W / 2, 25, TXT("Pareto: Laufzeit × Output-Tokens × Compilezeit (optimierte Fassungen)","Pareto: runtime × output tokens × compile time (optimized versions)"),
         { "text-anchor": "middle", "font-size": 17.5, "font-weight": 700, fill: "#0f172a" });
    text(svg, W / 2, 44, TXT("Blasengröße = Compilezeit optimiert in s · Zahlen: Tokens · Summe Ø-Laufzeit","Bubble size = optimized compile time in s · numbers: tokens · sum Ø runtime"),
         { "text-anchor": "middle", "font-size": 10.5, fill: "#5d6d7e" });
    el("rect", { x: plotL, y: plotT, width: plotR - plotL, height: plotB - plotT,
                 fill: "#f8fafc", stroke: "#e2e8f0" }, svg);
    [2, 3, 10, 30, 100, 300].forEach(t => {
      const ty = y(t);
      el("line", { x1: plotL, x2: plotR, y1: ty, y2: ty, stroke: "#dbe2ea", "stroke-width": 1 }, svg);
      text(svg, plotL - 10, ty, tickStr(t) + " s", { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 10.5, fill: "#5d6d7e" });
    });
    [10000, 12500, 15000, 17500, 20000, 22500].forEach(t => {
      const tx = x(t);
      el("line", { x1: tx, x2: tx, y1: plotT, y2: plotB, stroke: "#e1e5ea", "stroke-width": 1 }, svg);
      text(svg, tx, plotB + 16, (t / 1000) + "k", { "text-anchor": "middle", "font-size": 10.5, fill: "#5d6d7e" });
    });
    el("line", { x1: plotL, x2: plotR, y1: plotB, y2: plotB, stroke: "#8a97a6", "stroke-width": 1 }, svg);
    el("line", { x1: plotL, x2: plotL, y1: plotT, y2: plotB, stroke: "#8a97a6", "stroke-width": 1 }, svg);
    text(svg, (plotL + plotR) / 2, plotB + 44, TXT("Output-Tokens (tiktoken o200k_base, Summe über 10 Programme)","Output tokens (tiktoken o200k_base, sum over 10 programs)"),
         { "text-anchor": "middle", "font-size": 11, fill: "#1f2937" });
    const yl = text(svg, 0, 0, TXT("Summe Ø-Laufzeit [s], logarithmisch","Sum Ø runtime [s], logarithmic"),
                    { "text-anchor": "middle", "font-size": 11, fill: "#1f2937" });
    yl.setAttribute("transform", "translate(24," + ((plotT + plotB) / 2) + ") rotate(-90)");
    // Pareto-Front
    el("path", { d: frontier.map((r, i) => (i ? "L" : "M") + x(r.tokens).toFixed(1) + "," + y(r.time).toFixed(1)).join(" "),
                 fill: "none", stroke: "#334155", "stroke-width": 1.5, "stroke-dasharray": "6 4", opacity: 0.85 }, svg);
    // Klickbare Punkte + Labels
    rows.slice().sort((a, b) => (b.compile || 0) - (a.compile || 0)).forEach(r => {
      const px = x(r.tokens), py = y(r.time);
      const rad = Math.sqrt((52 + 12 * Math.sqrt(r.compile == null ? 0.25 : r.compile)) / Math.PI) * 1.35;
      const c = el("circle", { cx: px, cy: py, r: rad, fill: r.color, opacity: 0.82,
                               stroke: "#1f2937", "stroke-width": 0.8 }, svg);
      tip(c, r.name + TXT("\nOutput-Tokens: ","\nOutput tokens: ") + r.tokens + TXT("\nSumme Ø-Laufzeit: ","\nSum Ø runtime: ") + r.time.toFixed(3) + TXT(" s\nCompilezeit: "," s\nCompile time: ") +
          (r.compile == null ? TXT("nicht kompiliert","not compiled") : r.compile.toFixed(2) + " s"));
    });
    rows.forEach(r => {
      const pos = labelPos[r.name] || [r.tokens + 250, r.time * 1.15, "left", "center"];
      const lx = x(pos[0]), ly = y(pos[1]);
      const px = x(r.tokens), py = y(r.time);
      const g = el("g", { "pointer-events": "none" }, svg);
      el("line", { x1: px, y1: py, x2: lx, y2: ly, stroke: "#64748b", "stroke-width": 0.9 }, g);
      const l1 = r.name;
      const l2 = (r.tokens / 1000).toFixed(1) + "k Tok · " + r.time.toFixed(2) + "s" +
                 (r.compile == null ? TXT(" · n. komp."," · not compiled") : "");
      const w = Math.max(l1.length, l2.length) * 5.9 + 12;
      const h = 33;
      let bx = lx;
      if (pos[2] === "right") bx = lx - w; else if (pos[2] === "center") bx = lx - w / 2;
      let by = ly;
      if (pos[3] === "bottom") by = ly - h; else if (pos[3] === "center") by = ly - h / 2;
      el("rect", { x: bx, y: by, width: w, height: h, rx: 4,
                   fill: "#ffffff", opacity: 0.92, stroke: "#e2e8f0", "stroke-width": 0.7 }, g);
      text(g, bx + 6, by + 14, l1, { "font-size": 11, "font-weight": 600, fill: "#0f172a" });
      text(g, bx + 6, by + 27, l2, { "font-size": 10, fill: "#334155" });
    });
    // Legende Pareto-Front
    const lg = el("g", { "pointer-events": "none" }, svg);
    el("rect", { x: plotR - 282, y: plotT + 12, width: 270, height: 28, rx: 5,
                 fill: "#ffffff", opacity: 0.92, stroke: "#cbd5e1", "stroke-width": 0.7 }, lg);
    el("line", { x1: plotR - 272, x2: plotR - 250, y1: plotT + 26, y2: plotT + 26,
                 stroke: "#334155", "stroke-width": 1.5, "stroke-dasharray": "6 4" }, lg);
    text(lg, plotR - 244, plotT + 30, TXT("Pareto-Front (min. Tokens, min. Laufzeit)","Pareto front (min tokens, min runtime)"),
         { "font-size": 10, fill: "#0f172a" });
  }

  /* ---------- Heatmap: Optimierungsgewinn je Benchmark und Sprache ---------- */
  function optimizationGainChart(host) {
    const ser = latestSeries();
    if (!ser) { host.textContent = TXT("Keine Messdaten vorhanden","No measurement data available"); return; }
    const pairs = [
      ["Rust", "rust", "rust_opt"], ["Blood", "blood_orig", "blood"], ["C#", "csharp", "csharp_opt"],
      ["C", "c", "c_opt"], ["C++", "cpp", "cpp_opt"], ["Go", "go", "go_opt"],
      ["Goose", "goose", "goose_opt"], ["JavaScript", "javascript", "javascript_opt"],
      ["Python", "python_jit", "python_opt"]
    ];
    const benches = S.benchmarks;
    const mat = benches.map(b => pairs.map(p => {
      const u = (ser.time[p[1]] || {})[b], o = (ser.time[p[2]] || {})[b];
      return (u && o) ? u / o : 0;
    }));
    const vals = [];
    mat.forEach(row => row.forEach(v => { if (v > 0) vals.push(v); }));
    if (!vals.length) { host.textContent = TXT("Keine Daten für die Heatmap","No data for the heatmap"); return; }
    const vmin = Math.max(0.8, Math.min.apply(null, vals));
    const vmax = Math.max.apply(null, vals);
    const lmin = Math.log(vmin), lmax = Math.log(vmax);
    const tOf = v => (lmax > lmin) ? (Math.log(Math.max(vmin, Math.min(vmax, v))) - lmin) / (lmax - lmin) : 0.5;
    const W = 1120, H = 700;
    const left = 112, right = 104, top = 78, bottom = 56;
    const gridW = W - left - right, gridH = H - top - bottom;
    const cellW = gridW / pairs.length, cellH = gridH / benches.length;
    const svg = svgRoot(host, W, H, TXT("Optimierungsgewinn je Benchmark (Speedup optimiert / unoptimiert)","Optimization gain per benchmark (speedup optimized / unoptimized)"));
    text(svg, W / 2, 24, TXT("Optimierungsgewinn je Benchmark (Speedup optimiert / unoptimiert)","Optimization gain per benchmark (speedup optimized / unoptimized)"),
         { "text-anchor": "middle", "font-size": 17.5, "font-weight": 700, fill: "#0f172a" });
    benches.forEach((b, i) => {
      pairs.forEach((p, j) => {
        const v = mat[i][j];
        const x0 = left + j * cellW, y0 = top + i * cellH;
        const rect = el("rect", { x: x0, y: y0, width: cellW, height: cellH,
                                  fill: v > 0 ? ylgnColor(tOf(v)) : "#e2e8f0",
                                  stroke: "#ffffff", "stroke-width": 1 }, svg);
        if (v > 0) {
          const txt = v < 10 ? v.toFixed(2) + "×" : v.toFixed(0) + "×";
          const color = v > 20 ? "#ffffff" : "#0f172a";
          text(svg, x0 + cellW / 2, y0 + cellH / 2, txt,
               { "text-anchor": "middle", "dominant-baseline": "middle", "font-size": 10.5, fill: color });
          const u = (ser.time[p[1]] || {})[b], o = (ser.time[p[2]] || {})[b];
          tip(rect, p[0] + " – " + b + TXT("\nSpeedup optimiert/unoptimiert: ","\nSpeedup optimized/unoptimized: ") + v.toFixed(2) + "×\nunoptimiert: " +
              (u ? u.toFixed(4) : "–") + TXT(" s · optimiert: "," s · optimized: ") + (o ? o.toFixed(4) : "–") + " s");
        }
      });
      text(svg, left - 10, top + (i + 0.5) * cellH, b,
           { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11, fill: "#0f172a" });
    });
    pairs.forEach((p, j) => {
      text(svg, left + (j + 0.5) * cellW, top + gridH + 20, p[0],
           { "text-anchor": "middle", "font-size": 11, fill: "#0f172a" });
    });
    // Farblegende (log-Skala)
    const cbX = W - 86, cbW = 15, cbTop = top, cbH = gridH;
    const steps = 96;
    for (let k = 0; k < steps; k++) {
      const t = 1 - (k + 0.5) / steps;
      el("rect", { x: cbX, y: cbTop + (1 - t) * cbH, width: cbW, height: cbH / steps + 0.6,
                   fill: ylgnColor(t) }, svg);
    }
    el("rect", { x: cbX, y: cbTop, width: cbW, height: cbH, fill: "none", stroke: "#94a3b8", "stroke-width": 0.8 }, svg);
    const cbTicks = logTicksFor(vmin, vmax).filter(t => [1, 2, 3, 5, 10, 20, 30, 50, 100, 200, 300, 500].indexOf(t) >= 0);
    cbTicks.forEach(t => {
      const ty = cbTop + (1 - (Math.log(t) - lmin) / ((lmax - lmin) || 1)) * cbH;
      el("line", { x1: cbX + cbW, x2: cbX + cbW + 5, y1: ty, y2: ty, stroke: "#475569", "stroke-width": 0.8 }, svg);
      text(svg, cbX + cbW + 8, ty, t >= 1000 ? (t / 1000) + "k×" : t + "×",
           { "dominant-baseline": "middle", "font-size": 9.5, fill: "#334155" });
    });
    const cbl = text(svg, 0, 0, "Speedup (log-Skala)",
                     { "text-anchor": "middle", "font-size": 10.5, fill: "#1f2937" });
    cbl.setAttribute("transform", "translate(" + (W - 22) + "," + (cbTop + cbH / 2) + ") rotate(90)");
    // Fussnote
    text(svg, W / 2, H - 14,
         TXT("Werte > 1× = optimierte Fassung schneller; berechnet aus den Ø-Laufzeiten der Messreihe 14 (Blood unoptimiert aus blood_orig_0030_results.json).","Values > 1× = optimized version faster; calculated from the Ø runtimes of measurement series 14 (Blood unoptimized from blood_orig_0030_results.json)."),
         { "text-anchor": "middle", "font-size": 9.2, fill: "#5d6d7e" });
  }

  /* ---------- Gruppierte Balken (log-Skala): Compiler- und Goose-Vergleich ---------- */
  function logGroupedBars(host, cfg) {
    const benches = S.benchmarks;
    const all = [];
    cfg.series.forEach(s => s.values.forEach(v => { if (v > 0) all.push(v); }));
    if (!all.length) { host.textContent = TXT("Keine Daten vorhanden","No data available"); return; }
    const minV = Math.min.apply(null, all), maxV = Math.max.apply(null, all);
    const lo = Math.min(1, minV) * 0.72, hi = Math.max(1, maxV) * 1.25;
    const W = 1180, H = 570;
    const plotL = 84, plotR = W - 36, plotT = 94, plotB = H - 96;
    const svg = svgRoot(host, W, H, cfg.title);
    text(svg, W / 2, 24, cfg.title,
         { "text-anchor": "middle", "font-size": 17.5, "font-weight": 700, fill: "#0f172a" });
    // Legende
    let lx = plotL;
    const legendY = 48;
    cfg.series.forEach(s => {
      el("rect", { x: lx, y: legendY, width: 15, height: 11, fill: s.color, stroke: "#475569", "stroke-width": 0.5 }, svg);
      text(svg, lx + 20, legendY + 10, s.label, { "font-size": 11, fill: "#0f172a" });
      lx += 28 + s.label.length * 6.25;
    });
    el("rect", { x: plotL, y: plotT, width: plotR - plotL, height: plotB - plotT,
                 fill: "#f8fafc", stroke: "#e2e8f0" }, svg);
    const y = logScale(lo, hi, plotB, plotT);
    logTicksFor(lo, hi).forEach(t => {
      const ty = y(t);
      el("line", { x1: plotL, x2: plotR, y1: ty, y2: ty, stroke: t === 1 ? "#cbd5e1" : "#e1e5ea",
                   "stroke-width": 1 }, svg);
      text(svg, plotL - 10, ty, tickStr(t), { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 10.5, fill: "#5d6d7e" });
    });
    el("line", { x1: plotL, x2: plotR, y1: y(1), y2: y(1), stroke: "#222222", "stroke-width": 1.2 }, svg);
    const catW = (plotR - plotL) / benches.length;
    const groupW = Math.min(catW * 0.72, 66);
    const barW = groupW / cfg.series.length;
    benches.forEach((b, i) => {
      const cx = plotL + (i + 0.5) * catW;
      cfg.series.forEach((s, j) => {
        const val = s.values[i];
        if (!(val > 0)) return;
        const x0 = cx - groupW / 2 + j * barW;
        const y1 = y(1), yv = y(val);
        const rect = el("rect", { x: x0, y: Math.min(y1, yv), width: Math.max(barW - 1.5, 1),
                                  height: Math.max(Math.abs(y1 - yv), 0.8),
                                  fill: s.color, stroke: "#475569", "stroke-width": 0.4 }, svg);
        tip(rect, cfg.tip(j, i, val));
      });
      const lab = text(svg, 0, 0, b,
                       { "text-anchor": "end", "font-size": 10.5, fill: "#1f2937" });
      lab.setAttribute("transform", "translate(" + cx + "," + (plotB + 14) + ") rotate(-25)");
    });
    el("line", { x1: plotL, x2: plotR, y1: plotB, y2: plotB, stroke: "#8a97a6", "stroke-width": 1 }, svg);
    el("line", { x1: plotL, x2: plotL, y1: plotT, y2: plotB, stroke: "#8a97a6", "stroke-width": 1 }, svg);
    const yl = text(svg, 0, 0, cfg.ylabel,
                    { "text-anchor": "middle", "font-size": 11, fill: "#1f2937" });
    yl.setAttribute("transform", "translate(24," + ((plotT + plotB) / 2) + ") rotate(-90)");
  }

  function compilerComparisonChart(host) {
    if (!S.compiler || !S.compiler.means || !S.compiler.means.timings) {
      host.textContent = TXT("Keine Compiler-Vergleichsdaten vorhanden","No compiler comparison data available"); return;
    }
    const m = S.compiler.means.timings;
    const benches = S.benchmarks;
    const orig = benches.map(b => m.c_clang[b] / m.c[b]);
    const opt = benches.map(b => m.c_clang_opt[b] / m.c_opt[b]);
    logGroupedBars(host, {
      title: TXT("Compilervergleich GCC 16.2.1 vs. Clang 23.1.7 (<1 = Clang schneller)","Compiler comparison GCC 16.2.1 vs. Clang 23.1.7 (<1 = Clang faster)"),
      ylabel: TXT("Laufzeit Clang / GCC (log)","Runtime Clang / GCC (log)"),
      series: [
        { label: TXT("C Original: Clang/GCC","C original: Clang/GCC"), color: "#8fb3d9", values: orig },
        { label: TXT("C optimiert: Clang/GCC","C optimized: Clang/GCC"), color: "#f4b6b4", values: opt }
      ],
      tip: function (j, i, val) {
        const b = benches[i];
        if (j === 0) return TXT("C Original – ","C original – ") + b + "\nGCC: " + m.c[b].toFixed(4) + " s\nClang: " +
                            m.c_clang[b].toFixed(4) + " s\nClang/GCC: " + val.toFixed(2) + "×";
        return TXT("C optimiert – ","C optimized – ") + b + "\nGCC: " + m.c_opt[b].toFixed(4) + " s\nClang: " +
               m.c_clang_opt[b].toFixed(4) + " s\nClang/GCC: " + val.toFixed(2) + "×";
      }
    });
  }

  function gooseCompilerChart(host) {
    if (!S.gooseCompiler || !S.gooseCompiler.means || !S.gooseCompiler.means.timings) {
      host.textContent = TXT("Keine Goose-Compilerdaten vorhanden","No Goose compiler data available"); return;
    }
    const m = S.gooseCompiler.means.timings;
    const benches = S.benchmarks;
    const src = benches.map(b => m.goose[b] / m.goose_opt_gcc[b]);
    const comp = benches.map(b => m.goose_opt_gcc[b] / m.goose_opt[b]);
    logGroupedBars(host, {
      title: "Goose: Quellcode- vs. Compileroptimierung",
      ylabel: TXT("Speedup-Faktor (>1 = schneller)","Speedup factor (>1 = faster)"),
      series: [
        { label: TXT("Quellcode-Optimierung (goose / goose_opt GCC)","Source-code optimization (goose / goose_opt GCC)"), color: "#a05195", values: src },
        { label: TXT("Compiler-Effekt (goose_opt GCC / goose_opt Clang)","Compiler effect (goose_opt GCC / goose_opt Clang)"), color: "#6a3d9a", values: comp }
      ],
      tip: function (j, i, val) {
        const b = benches[i];
        if (j === 0) return "Goose – " + b + "\nQuellcode-Optimierung: " + val.toFixed(2) + "×\nGoose (GCC): " +
                            m.goose[b].toFixed(4) + " s\nGoose opt (GCC): " + m.goose_opt_gcc[b].toFixed(4) + " s";
        return "Goose – " + b + "\nCompiler-Effekt: " + val.toFixed(2) + "×\nGoose opt (GCC): " +
               m.goose_opt_gcc[b].toFixed(4) + " s\nGoose opt (Clang): " + m.goose_opt[b].toFixed(4) + " s";
      }
    });
  }

  /* ---------- Multicore-Skalierung (Linienchart je Test) ---------- */
  function parallelScalingChart(host) {
    const ps = S.parallelScaling;
    if (!ps || !ps.benchmarks) { host.textContent = TXT("Keine Skalierungsdaten vorhanden","No scaling data available"); return; }
    const test = host.getAttribute("data-test") || (ps.tests && ps.tests[0]) || Object.keys(ps.benchmarks)[0];
    const entry = ps.benchmarks[test];
    if (!entry || !entry.variants) { host.textContent = TXT("Keine Daten für ","No data for ") + test; return; }
    const levels = ps.threads || [1, 2, 4, 6, 12];
    const defs = [
      ["rust_opt", TXT("Rust optimiert","Rust optimized"), "#f58518"], ["blood", TXT("Blood optimiert","Blood optimized"), "#e45756"],
      ["csharp_opt", TXT("C# optimiert","C# optimized"), "#bcbd22"], ["c_opt", TXT("C optimiert","C optimized"), "#7f9bb8"],
      ["cpp_opt", TXT("C++ optimiert","C++ optimized"), "#b279a2"], ["go_opt", TXT("Go optimiert","Go optimized"), "#54a24b"],
      ["goose_opt", TXT("Goose optimiert","Goose optimized"), "#6a3d9a"]
    ].filter(d => entry.variants[d[0]]);
    if (!host._psActive) host._psActive = new Set(defs.map(d => d[0]));
    const active = host._psActive;
    const W = 1240, H = 600;
    const marginL = 72, marginR = 34, gap = 74;
    const panelW = (W - marginL - marginR - gap) / 2;
    const plotT = 82, plotB = 424;
    const leftA = marginL, leftB = marginL + panelW + gap;
    const svg = svgRoot(host, W, H, TXT("Multicore-Skalierung ","Multicore scaling ") + test);
    const argsTxt = (entry.args && entry.args.length) ? " " + entry.args.join(" ") : "";
    text(svg, W / 2, 24, TXT("Multicore-Skalierung: ","Multicore scaling: ") + test + argsTxt + TXT(" (optimierte Fassungen)"," (optimized versions)"),
         { "text-anchor": "middle", "font-size": 17.5, "font-weight": 700, fill: "#0f172a" });
    text(svg, W / 2, 44,
         TXT("Speedup = T(1)/T(n), Effizienz = Speedup/n · Median aus 2 Läufen · 6 physische Kerne (CPUs 0–5), 12 logische Threads (CPUs 0–11)","Speedup = T(1)/T(n), efficiency = speedup/n · median from 2 runs · 6 physical cores (CPUs 0–5), 12 logical threads (CPUs 0–11)"),
         { "text-anchor": "middle", "font-size": 10.5, fill: "#5d6d7e" });
    const x = linScale(0, 12, 0, panelW - 6);
    function drawPanel(offset, title, ylabel, ymax, tickStep) {
      const py = plotB - plotT;
      el("rect", { x: offset, y: plotT, width: panelW, height: py,
                   fill: "#f8fafc", stroke: "#e2e8f0" }, svg);
      text(svg, offset + panelW / 2, plotT - 8, title,
           { "text-anchor": "middle", "font-size": 12, "font-weight": 700, fill: "#0f172a" });
      for (let v = 0; v <= ymax + 1e-9; v += tickStep) {
        const ty = plotB - (v / ymax) * py;
        el("line", { x1: offset, x2: offset + panelW, y1: ty, y2: ty, stroke: "#dbe2ea", "stroke-width": 0.8 }, svg);
        text(svg, offset - 9, ty, stepLabel(v), { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 9.5, fill: "#5d6d7e" });
      }
      levels.forEach(n => {
        const tx = offset + x(n);
        el("line", { x1: tx, x2: tx, y1: plotT, y2: plotB, stroke: "#e1e5ea", "stroke-width": 0.8 }, svg);
        text(svg, tx, plotB + 15, String(n), { "text-anchor": "middle", "font-size": 9.5, fill: "#5d6d7e" });
      });
      el("line", { x1: offset, x2: offset + panelW, y1: plotB, y2: plotB, stroke: "#8a97a6", "stroke-width": 1 }, svg);
      el("line", { x1: offset, x2: offset, y1: plotT, y2: plotB, stroke: "#8a97a6", "stroke-width": 1 }, svg);
      text(svg, offset + panelW / 2, plotB + 32, TXT("logische CPUs / Threads (taskset + Thread-Limit)","logical CPUs / threads (taskset + thread limit)"),
           { "text-anchor": "middle", "font-size": 10, fill: "#1f2937" });
      const yl = text(svg, 0, 0, ylabel, { "text-anchor": "middle", "font-size": 10, fill: "#1f2937" });
      yl.setAttribute("transform", "translate(" + (offset - 50) + "," + ((plotT + plotB) / 2) + ") rotate(-90)");
    }
    const maxSpeed = Math.max(7, Math.max.apply(null, levels) * 1.05);
    drawPanel(leftA, "Speedup", TXT("Speedup gegenüber 1 CPU","Speedup vs. 1 CPU"), maxSpeed, maxSpeed > 10 ? 2 : 1);
    drawPanel(leftB, TXT("Effizienz","Efficiency"), TXT("Parallele Effizienz = Speedup / Threads [%]","Parallel efficiency = speedup / threads [%]"), 105, 20);
    const ySpeed = v => plotB - (v / maxSpeed) * (plotB - plotT);
    const yEff = v => plotB - (v / 105) * (plotB - plotT);
    // Ideale Linie
    el("line", { x1: leftA + x(levels[0]), y1: ySpeed(levels[0]),
                 x2: leftA + x(levels[levels.length - 1]), y2: ySpeed(levels[levels.length - 1]),
                 stroke: "#64748b", "stroke-width": 1.3, "stroke-dasharray": "6 4" }, svg);
    defs.forEach(d => {
      const v = d[0], color = d[2];
      if (!active.has(v)) return;
      const ptsSp = [], ptsEff = [];
      levels.forEach(n => {
        const lv = entry.variants[v][String(n)];
        if (!lv) return;
        if (lv.speedup != null) ptsSp.push({ n: n, val: lv.speedup, lv: lv });
        if (lv.efficiency_pct != null) ptsEff.push({ n: n, val: lv.efficiency_pct, lv: lv });
      });
      if (ptsSp.length) {
        el("path", { d: ptsSp.map((p, i) => (i ? "L" : "M") + (leftA + x(p.n)).toFixed(1) + "," + ySpeed(p.val).toFixed(1)).join(" "),
                     fill: "none", stroke: color, "stroke-width": 1.9 }, svg);
        ptsSp.forEach(p => {
          const c = el("circle", { cx: leftA + x(p.n), cy: ySpeed(p.val), r: 3.4, fill: color,
                                   stroke: "#333", "stroke-width": 0.5 }, svg);
          tip(c, test + " – " + d[1] + "\n" + p.n + " CPUs · " + p.lv.wall_median_s.toFixed(3) +
              " s\nSpeedup: " + p.val.toFixed(2) + "×\nEffizienz: " +
              (p.lv.efficiency_pct == null ? "–" : p.lv.efficiency_pct.toFixed(1) + " %"));
        });
      }
      if (ptsEff.length) {
        el("path", { d: ptsEff.map((p, i) => (i ? "L" : "M") + (leftB + x(p.n)).toFixed(1) + "," + yEff(p.val).toFixed(1)).join(" "),
                     fill: "none", stroke: color, "stroke-width": 1.9 }, svg);
        ptsEff.forEach(p => {
          const c = el("circle", { cx: leftB + x(p.n), cy: yEff(p.val), r: 3.4, fill: color,
                                   stroke: "#333", "stroke-width": 0.5 }, svg);
          tip(c, test + " – " + d[1] + "\n" + p.n + " CPUs · " + p.lv.wall_median_s.toFixed(3) +
              " s\nSpeedup: " + (p.lv.speedup == null ? "–" : p.lv.speedup.toFixed(2) + "×") +
              "\nEffizienz: " + p.val.toFixed(1) + " %");
        });
      }
    });
    // Legende (klickbar)
    const legendItems = [{ label: "ideal linear", color: "#64748b", ideal: true }].concat(
      defs.map(d => ({ label: d[1], color: d[2], v: d[0] })));
    const cols = 4, colW = 280, legX0 = (W - cols * colW) / 2, legY0 = 502;
    legendItems.forEach((it, i) => {
      const lx = legX0 + (i % cols) * colW, ly = legY0 + Math.floor(i / cols) * 24;
      const visible = it.ideal || active.has(it.v);
      const lg = el("g", { cursor: it.ideal ? "default" : "pointer", opacity: visible ? 1 : 0.35 }, svg);
      el("line", { x1: lx, x2: lx + 26, y1: ly, y2: ly, stroke: it.color, "stroke-width": 2.4,
                   "stroke-dasharray": it.ideal ? "6 4" : "" }, lg);
      text(lg, lx + 33, ly, it.label, { "dominant-baseline": "middle", "font-size": 10.5, fill: "#1f2937" });
      if (!it.ideal) {
        lg.addEventListener("click", () => {
          if (active.has(it.v)) active.delete(it.v); else active.add(it.v);
          parallelScalingChart(host);
        });
      }
    });
  }
  /* ---------- Break-even / Amortisation (Time-to-Result ueber N Durchlaeufe) ---------- */
  function breakEvenChart(host) {
    const ins = S.insights && S.insights.break_even;
    if (!ins || !ins.rows || !ins.rows.length) { host.textContent = TXT("Keine Break-even-Daten vorhanden","No break-even data available"); return; }
    const levels = ins.runs_axis || [1, 2, 5, 10, 20, 30, 50, 75, 100];
    const rows = ins.rows;
    let maxVal = 1, minVal = Infinity;
    rows.forEach(r => {
      levels.forEach(n => {
        if (r.compile_s != null) { const v = r.compile_s + n * r.run_sum_s; maxVal = Math.max(maxVal, v); minVal = Math.min(minVal, v); }
        if (r.incremental_s != null) { const v = r.incremental_s + n * r.run_sum_s; maxVal = Math.max(maxVal, v); minVal = Math.min(minVal, v); }
      });
    });
    const lo = Math.max(0.5, minVal * 0.65), hi = maxVal * 1.18;
    const W = 1240, H = 600;
    const marginL = 78, marginR = 32, gap = 82;
    const panelW = (W - marginL - marginR - gap) / 2;
    const plotT = 92, plotB = 466;
    const svg = svgRoot(host, W, H, TXT("Break-even: Time-to-Result als Funktion der Benchmark-Durchläufe","Break-even: time-to-result as a function of benchmark runs"));
    text(svg, W / 2, 24, TXT("Break-even / Amortisation: Time-to-Result über die Anzahl Benchmark-Durchläufe","Break-even / amortization: time-to-result over the number of benchmark runs"),
         { "text-anchor": "middle", "font-size": 17.5, "font-weight": 700, fill: "#0f172a" });
    text(svg, W / 2, 44, TXT("Time-to-Result(N) = Compilezeit + N × Summe Ø-Laufzeit (10 Benchmarks) · logarithmische Achsen · Baseline C","Time-to-result(N) = compile time + N × sum Ø runtime (10 benchmarks) · logarithmic axes · baseline C"),
         { "text-anchor": "middle", "font-size": 10.5, fill: "#5d6d7e" });
    const x0 = Math.log(levels[0]), x1 = Math.log(levels[levels.length - 1]);
    function drawPanel(offset, title, key, compileKey) {
      el("rect", { x: offset, y: plotT, width: panelW, height: plotB - plotT,
                   fill: "#f8fafc", stroke: "#e2e8f0" }, svg);
      text(svg, offset + panelW / 2, plotT - 10, title,
           { "text-anchor": "middle", "font-size": 12, "font-weight": 700, fill: "#0f172a" });
      const y = logScale(lo, hi, plotB, plotT);
      const x = n => offset + (Math.log(n) - x0) / (x1 - x0) * (panelW - 8);
      const ticks = logTicksFor(lo, hi).filter(t => t >= 1);
      ticks.forEach(t => {
        const ty = y(t);
        el("line", { x1: offset, x2: offset + panelW, y1: ty, y2: ty, stroke: "#dbe2ea", "stroke-width": 0.8 }, svg);
        text(svg, offset - 9, ty, tickStr(t) + " s", { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 9.5, fill: "#5d6d7e" });
      });
      levels.forEach(n => {
        const tx = x(n);
        el("line", { x1: tx, x2: tx, y1: plotT, y2: plotB, stroke: "#e1e5ea", "stroke-width": 0.8 }, svg);
        text(svg, tx, plotB + 15, String(n), { "text-anchor": "middle", "font-size": 9.5, fill: "#5d6d7e" });
      });
      el("line", { x1: offset, x2: offset + panelW, y1: plotB, y2: plotB, stroke: "#8a97a6", "stroke-width": 1 }, svg);
      el("line", { x1: offset, x2: offset, y1: plotT, y2: plotB, stroke: "#8a97a6", "stroke-width": 1 }, svg);
      text(svg, offset + panelW / 2, plotB + 33, TXT("Anzahl Benchmark-Durchläufe (log)","Number of benchmark runs (log)"),
           { "text-anchor": "middle", "font-size": 10, fill: "#1f2937" });
      const yl = text(svg, 0, 0, "Time-to-Result [s] (log)",
                      { "text-anchor": "middle", "font-size": 10, fill: "#1f2937" });
      yl.setAttribute("transform", "translate(" + (offset - 50) + "," + ((plotT + plotB) / 2) + ") rotate(-90)");
      rows.forEach(r => {
        const c = r[compileKey];
        if (c == null) return;
        const color = COLORS[r.variant] || "#4c78a8";
        const pts = levels.map(n => ({ n: n, val: c + n * r.run_sum_s }));
        el("path", { d: pts.map((p, i) => (i ? "L" : "M") + x(p.n).toFixed(1) + "," + y(p.val).toFixed(1)).join(" "),
                     fill: "none", stroke: color, "stroke-width": r.variant === "c_opt" ? 2.8 : 2.0 }, svg);
        pts.forEach(p => {
          const circle = el("circle", { cx: x(p.n), cy: y(p.val), r: 3.2, fill: color,
                                        stroke: "#333", "stroke-width": 0.5 }, svg);
          tip(circle, r.language + " – " + p.n + TXT(" Durchlauf(e)\nTime-to-Result: "," run(s)\nTime-to-Result: ") + p.val.toFixed(2) +
              " s\n" + (compileKey === "compile_s" ? "Compile" : "Inkrementell") + ": " + c.toFixed(2) +
              TXT(" s\\nLaufzeit je Durchlauf: "," s\nRuntime per run: ") + r.run_sum_s.toFixed(3) + " s");
        });
      });
    }
    drawPanel(marginL, "Clean Build", "clean", "compile_s");
    drawPanel(marginL + panelW + gap, TXT("Inkrementeller Rebuild","Incremental rebuild"), "incremental", "incremental_s");
    // Legende
    const cols = 4, colW = 280, legX0 = (W - cols * colW) / 2, legY0 = 510;
    rows.forEach((r, i) => {
      const lx = legX0 + (i % cols) * colW, ly = legY0 + Math.floor(i / cols) * 22;
      el("line", { x1: lx, x2: lx + 24, y1: ly, y2: ly, stroke: COLORS[r.variant] || "#4c78a8",
                   "stroke-width": 2.4 }, svg);
      text(svg, lx + 30, ly, r.language, { "dominant-baseline": "middle", "font-size": 10.5, fill: "#1f2937" });
    });
  }

  /* ---------- Gewinner-/Spezialisten-Matrix ---------- */
  function winnerMatrixChart(host) {
    const wm = S.insights && S.insights.winner_matrix;
    if (!wm || !wm.benchmarks) { host.textContent = TXT("Keine Gewinner-Matrix vorhanden","No winner matrix available"); return; }
    const benches = wm.benchmarks, variants = wm.variants, names = wm.names || {};
    const ratios = [];
    benches.forEach(b => b.ranking.forEach(r => { if (r.ratio_to_winner > 0) ratios.push(r.ratio_to_winner); }));
    if (!ratios.length) { host.textContent = TXT("Keine Daten vorhanden","No data available"); return; }
    const maxRatio = Math.max.apply(null, ratios);
    const lmax = Math.log(maxRatio > 1 ? maxRatio : 2);
    const stops = [[0, "#fff7e6"], [0.125, "#fee6ce"], [0.25, "#fdd0a2"], [0.375, "#fdae6b"],
                   [0.5, "#fd8d3c"], [0.625, "#e6550d"], [0.75, "#d94801"], [0.875, "#a63603"], [1, "#7f2704"]];
    function ratioColor(t) {
      t = Math.max(0, Math.min(1, t));
      for (let i = 1; i < stops.length; i++) {
        if (t <= stops[i][0]) {
          const a = stops[i - 1], b = stops[i];
          return mixHex(a[1], b[1], (t - a[0]) / ((b[0] - a[0]) || 1));
        }
      }
      return stops[stops.length - 1][1];
    }
    const W = 1120, H = 700;
    const left = 116, right = 38, top = 78, bottom = 62;
    const gridW = W - left - right, gridH = H - top - bottom;
    const cellW = gridW / variants.length, cellH = gridH / benches.length;
    const svg = svgRoot(host, W, H, TXT("Gewinner-Matrix: schnellste optimierte Variante je Benchmark","Winner matrix: fastest optimized variant per benchmark"));
    text(svg, W / 2, 24, TXT("Gewinner-/Spezialisten-Matrix: Zeit relativ zum schnellsten Kandidaten je Benchmark","Winner/specialist matrix: time relative to the fastest candidate per benchmark"),
         { "text-anchor": "middle", "font-size": 17.5, "font-weight": 700, fill: "#0f172a" });
    text(svg, W / 2, 44, TXT("Zellwert = Zeit / Gewinnerzeit (1,00× = schnellste optimierte Variante); Farbe logarithmisch; dunkler Rahmen = Gewinner.","Cell value = time / winner time (1.00× = fastest optimized variant); color logarithmic; darker border = winner."),
         { "text-anchor": "middle", "font-size": 10.5, fill: "#5d6d7e" });
    benches.forEach((b, i) => {
      text(svg, left - 10, top + (i + 0.5) * cellH, b.benchmark,
           { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11, fill: "#0f172a" });
      b.ranking.forEach((r, j) => {
        const ratio = r.ratio_to_winner || 1;
        const t = Math.log(Math.max(1, ratio)) / lmax;
        const x0 = left + j * cellW, y0 = top + i * cellH;
        const isWinner = r.variant === b.winner;
        const rect = el("rect", { x: x0, y: y0, width: cellW, height: cellH,
                                  fill: ratioColor(t), stroke: isWinner ? "#0f172a" : "#ffffff",
                                  "stroke-width": isWinner ? 1.8 : 1 }, svg);
        const txt = ratio < 10 ? ratio.toFixed(2) + "×" : ratio.toFixed(0) + "×";
        text(svg, x0 + cellW / 2, y0 + cellH / 2, txt,
             { "text-anchor": "middle", "dominant-baseline": "middle", "font-size": 10.5,
               "font-weight": isWinner ? 700 : 400, fill: t > 0.55 ? "#ffffff" : "#0f172a" });
        tip(rect, b.benchmark + " – " + r.language + "\nZeit: " + r.time_s.toFixed(4) + TXT(" s\\nRelativ zum Gewinner: "," s\nRelative to winner: ") +
            ratio.toFixed(2) + "×\nGewinner: " + b.winner_name + " (" + b.winner_time_s.toFixed(4) + " s)");
      });
    });
    variants.forEach((v, j) => {
      text(svg, left + (j + 0.5) * cellW, top + gridH + 20, names[v] || v,
           { "text-anchor": "middle", "font-size": 10.5, fill: "#0f172a" });
    });
    text(svg, W / 2, H - 14,
         TXT("Daten: Messreihe 14 (Ø-Laufzeit optimierte Varianten); Abstand zu Platz 2/3 siehe Tabelle.","Data: measurement series 14 (Ø runtime optimized variants); gap to 2nd/3rd place see table."),
         { "text-anchor": "middle", "font-size": 9.2, fill: "#5d6d7e" });
  }

  /* ---------- Ranking-Sensitivitaet (Monte-Carlo-Rangverteilung) ---------- */
  function rankingSensitivityChart(host) {
    const rs = S.insights && S.insights.ranking_sensitivity;
    if (!rs || !rs.monte_carlo) { host.textContent = TXT("Keine Sensitivitätsdaten vorhanden","No sensitivity data available"); return; }
    const mc = rs.monte_carlo.ranking;
    const entries = Object.keys(mc).map(v => Object.assign({ variant: v }, mc[v]));
    entries.sort((a, b) => a.mean_rank - b.mean_rank);
    const nRanks = entries.length;
    const rankColors = ["#216e39", "#41ab5d", "#74c476", "#c7e9c0", "#fee6ce", "#fdae6b", "#d9480f", "#7f2704"];
    const W = 1120, H = 70 + entries.length * 42 + 55;
    const left = 130, right = 190, top = 86, barW = W - left - right;
    const svg = svgRoot(host, W, H, TXT("Ranking-Sensitivität: Rangverteilung unter Zufallsgewichten","Ranking sensitivity: rank distribution under random weights"));
    text(svg, W / 2, 24, TXT("Ranking-Sensitivität: Rangverteilung unter 20.000 Zufallsgewichtungen","Ranking sensitivity: rank distribution under 20,000 random weightings"),
         { "text-anchor": "middle", "font-size": 17.5, "font-weight": 700, fill: "#0f172a" });
    text(svg, W / 2, 44, TXT("Gewichte für Geschwindigkeit, Speicher, Compilezeit, Tokens und Energie unabhängig gleichverteilt in [0; 5] · Balken = Wahrscheinlichkeit je Platz.","Weights for speed, memory, compile time, tokens, and energy independently uniformly distributed in [0; 5] · bars = probability per rank."),
         { "text-anchor": "middle", "font-size": 10.5, fill: "#5d6d7e" });
    // Legende
    let lx = left;
    for (let k = 0; k < nRanks; k++) {
      el("rect", { x: lx, y: 60, width: 12, height: 10, fill: rankColors[k] || "#94a3b8", stroke: "#475569", "stroke-width": 0.4 }, svg);
      text(svg, lx + 16, 69, TXT("Platz ","Rank ") + (k + 1), { "font-size": 9.5, fill: "#1f2937" });
      lx += 66;
    }
    entries.forEach((e, i) => {
      const y = top + i * 42;
      text(svg, left - 12, y + 17, e.name, { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11.5, "font-weight": 600, fill: "#0f172a" });
      let cx = left;
      const rect = el("rect", { x: left, y: y, width: barW, height: 26, fill: "#f1f5f9", stroke: "#e2e8f0" }, svg);
      e.rank_probs.forEach((p, k) => {
        const w = p * barW;
        if (w > 0.2) {
          const seg = el("rect", { x: cx, y: y, width: w, height: 26, fill: rankColors[k] || "#94a3b8" }, svg);
          tip(seg, e.name + "\nPlatz " + (k + 1) + ": " + (p * 100).toFixed(1) + " %");
        }
        cx += w;
      });
      text(svg, left + barW + 12, y + 12, TXT("Ø Rang ","Ø rank ") + e.mean_rank.toFixed(2) + " · P(1) " + e.top1_pct.toFixed(1) + " %",
           { "dominant-baseline": "middle", "font-size": 10.5, fill: "#0f172a" });
      text(svg, left + barW + 12, y + 25, "Top 3: " + e.top3_pct.toFixed(1) + " %",
           { "dominant-baseline": "middle", "font-size": 9.5, fill: "#5d6d7e" });
    });
    text(svg, left, H - 12,
         TXT("Sortiert nach mittlerem Rang; Details zu Szenarien (Standard, gleich, nur Geschwindigkeit, …) in der Tabelle.","Sorted by mean rank; details on scenarios (standard, equal, speed only, …) in the table."),
         { "font-size": 9.2, fill: "#5d6d7e" });
  }

  /* ---------- Korrelationen: Compilezeit/Laufzeit/Tokens ---------- */
  function effortCorrelationChart(host) {
    const ep = S.insights && S.insights.effort_profile;
    if (!ep || !ep.rows) { host.textContent = TXT("Keine Profildaten vorhanden","No profile data available"); return; }
    const rows = ep.rows;
    const corrMap = {};
    ep.correlations.forEach(c => { corrMap[c.label] = c; });
    const compiled = rows.filter(r => r.compile_s != null);
    const W = 1240, H = 590;
    const marginL = 78, marginR = 32, gap = 82;
    const panelW = (W - marginL - marginR - gap) / 2;
    const plotT = 96, plotB = H - 94;
    const svg = svgRoot(host, W, H, TXT("Korrelationen: Compilezeit, Output-Tokens und Laufzeit","Correlations: compile time, output tokens, and runtime"));
    text(svg, W / 2, 24, TXT("Aufwand vs. Laufzeit: Compilezeit, Output-Tokens und Codezeilen","Effort vs. runtime: compile time, output tokens, and lines of code"),
         { "text-anchor": "middle", "font-size": 17.5, "font-weight": 700, fill: "#0f172a" });
    text(svg, W / 2, 44, TXT("Rangkorrelationen (Spearman) sind bei n≤9 nur indikativ; Punktfarbe = Sprache, Tooltip zeigt alle Werte.","Rank correlations (Spearman) are only indicative for n≤9; point color = language, tooltip shows all values."),
         { "text-anchor": "middle", "font-size": 10.5, fill: "#5d6d7e" });
    // Linkes Panel: Compilezeit vs Laufzeit (kompilierte)
    const cTimes = compiled.map(r => r.time_s), cComp = compiled.map(r => r.compile_s);
    const xl0 = Math.min.apply(null, cComp) * 0.72, xl1 = Math.max.apply(null, cComp) * 1.25;
    const yl0 = Math.min.apply(null, cTimes) * 0.82, yl1 = Math.max.apply(null, cTimes) * 1.18;
    function panel(offset, title, xLabel, xTicks, xScaleFn, yDomain, yTicks, yLabel, pts, rhoLabel, rho) {
      el("rect", { x: offset, y: plotT, width: panelW, height: plotB - plotT, fill: "#f8fafc", stroke: "#e2e8f0" }, svg);
      text(svg, offset + panelW / 2, plotT - 10, title, { "text-anchor": "middle", "font-size": 12, "font-weight": 700, fill: "#0f172a" });
      const y = logScale(yDomain[0], yDomain[1], plotB, plotT);
      yTicks.forEach(t => {
        const ty = y(t);
        el("line", { x1: offset, x2: offset + panelW, y1: ty, y2: ty, stroke: "#dbe2ea", "stroke-width": 0.8 }, svg);
        text(svg, offset - 9, ty, tickStr(t), { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 9.5, fill: "#5d6d7e" });
      });
      xTicks.forEach(t => {
        const tx = xScaleFn(t, offset);
        el("line", { x1: tx, x2: tx, y1: plotT, y2: plotB, stroke: "#e1e5ea", "stroke-width": 0.8 }, svg);
        text(svg, tx, plotB + 15, tickStr(t), { "text-anchor": "middle", "font-size": 9.5, fill: "#5d6d7e" });
      });
      el("line", { x1: offset, x2: offset + panelW, y1: plotB, y2: plotB, stroke: "#8a97a6", "stroke-width": 1 }, svg);
      el("line", { x1: offset, x2: offset, y1: plotT, y2: plotB, stroke: "#8a97a6", "stroke-width": 1 }, svg);
      text(svg, offset + panelW / 2, plotB + 33, xLabel, { "text-anchor": "middle", "font-size": 10, fill: "#1f2937" });
      const yl = text(svg, 0, 0, yLabel, { "text-anchor": "middle", "font-size": 10, fill: "#1f2937" });
      yl.setAttribute("transform", "translate(" + (offset - 50) + "," + ((plotT + plotB) / 2) + ") rotate(-90)");
      text(svg, offset + 10, plotT + 18, rhoLabel + (rho == null ? "" : "ρ = " + rho.toFixed(2)),
           { "font-size": 10, fill: "#334155" });
      pts.forEach(p => {
        const px = xScaleFn(p.x, offset), py = y(p.y);
        const color = COLORS[p.variant] || "#4c78a8";
        const circle = el("circle", { cx: px, cy: py, r: p.r || 6, fill: color, opacity: 0.85,
                                      stroke: "#1f2937", "stroke-width": 0.7 }, svg);
        tip(circle, p.tip);
        const lx = px + p.dx, ly = py + p.dy;
        text(svg, lx, ly, p.name, { "text-anchor": p.anchor || "start", "dominant-baseline": "middle",
                                    "font-size": 10.5, "font-weight": 600, fill: "#0f172a" });
      });
    }
    const xlog = (v, off) => off + (Math.log(v) - Math.log(xl0)) / (Math.log(xl1) - Math.log(xl0)) * (panelW - 8);
    const cOffsets = {
      "C": [8, -9, "start"], "C++": [8, 8, "start"], "Blood": [8, -2, "start"], "Rust": [8, -5, "start"],
      "Go": [8, 0, "start"], "Goose": [8, -8, "start"], "C#": [-8, -8, "end"]
    };
    const leftPts = compiled.map(r => ({
      x: r.compile_s, y: r.time_s, variant: r.variant, name: r.language,
      dx: (cOffsets[r.language] || [8, 0])[0], dy: (cOffsets[r.language] || [8, 0])[1],
      anchor: (cOffsets[r.language] || [8, 0, "start"])[2],
      tip: r.language + TXT("\nCompilezeit: ","\nCompile time: ") + r.compile_s.toFixed(2) + TXT(" s\nSumme Ø-Laufzeit: "," s\nSum Ø runtime: ") + r.time_s.toFixed(3) +
           TXT(" s\nOutput-Tokens: "," s\nOutput tokens: ") + r.tokens + TXT("\nCodezeilen: ","\nLines of code: ") + r.code_lines,
    }));
    const corrComp = corrMap["Laufzeit vs. Compilezeit"] || {};
    panel(marginL, TXT("Compilezeit vs. Laufzeit (kompiliert)","Compile time vs. runtime (compiled)"), TXT("Compilezeit [s] (log)","Compile time [s] (log)"),
          logTicksFor(xl0, xl1), (t, off) => off + (Math.log(t) - Math.log(xl0)) / (Math.log(xl1) - Math.log(xl0)) * (panelW - 8),
          [yl0, yl1], logTicksFor(yl0, yl1), TXT("Summe Ø-Laufzeit [s] (log)","Sum Ø runtime [s] (log)"), leftPts,
          "Spearman (n=" + (corrComp.n || compiled.length) + "): ", corrComp.rho);
    // Rechtes Panel: Output-Tokens vs Laufzeit (alle 9)
    const tks = rows.map(r => r.tokens), tms = rows.map(r => r.time_s);
    const xr0 = 9000, xr1 = Math.max.apply(null, tks) * 1.08;
    const yr0 = Math.min.apply(null, tms) * 0.78, yr1 = Math.max.apply(null, tms) * 1.35;
    const rOffsets = {
      "Rust": [8, -2, "start"], "Blood": [8, -9, "start"], "C#": [8, -9, "start"], "C": [-8, 9, "end"],
      "C++": [8, 10, "start"], "Go": [8, -4, "start"], "Goose": [8, -2, "start"],
      "JavaScript": [8, -8, "start"], "Python": [8, -2, "start"]
    };
    const rightPts = rows.map(r => ({
      x: r.tokens, y: r.time_s, variant: r.variant, name: r.language,
      dx: (rOffsets[r.language] || [8, 0])[0], dy: (rOffsets[r.language] || [8, 0])[1],
      anchor: (rOffsets[r.language] || [8, 0, "start"])[2],
      tip: r.language + TXT("\nOutput-Tokens: ","\nOutput tokens: ") + r.tokens + TXT("\nSumme Ø-Laufzeit: ","\nSum Ø runtime: ") + r.time_s.toFixed(3) +
           TXT(" s\nCodezeilen: "," s\nLines of code: ") + r.code_lines + TXT("\nLeistung/Token: ","\nPerformance/token: ") + (r.eff_token == null ? "–" : r.eff_token.toFixed(1)),
    }));
    const xlin = (v, off) => off + (v - xr0) / (xr1 - xr0) * (panelW - 8);
    const corrTok = corrMap["Laufzeit vs. Output-Tokens"] || {};
    const xTicks = [10000, 12000, 14000, 16000, 18000, 20000].filter(t => t >= xr0 && t <= xr1);
    panel(marginL + panelW + gap, TXT("Output-Tokens vs. Laufzeit (alle 9)","Output tokens vs. runtime (all 9)"), TXT("Output-Tokens (Summe über 10 Programme)","Output tokens (sum over 10 programs)"),
          xTicks, xlin, [yr0, yr1], logTicksFor(yr0, yr1), TXT("Summe Ø-Laufzeit [s] (log)","Sum Ø runtime [s] (log)"), rightPts,
          "Spearman (n=" + (corrTok.n || rows.length) + "): ", corrTok.rho);
  }

  /* ---------- Tabellen-Werkzeuge: Sortierung, Filter, CI, CSV ---------- */
  function parseSortValue(text) {
    const s = String(text).replace(/\u00d7/g, "").replace(/±.*$/, "").replace(/\s+/g, "").replace(",", ".");
    if (s === "" || s === "–" || s === "-") return { num: -Infinity, str: "" };
    const n = Number(s);
    if (!Number.isNaN(n)) return { num: n, str: s };
    return { num: NaN, str: String(text).toLowerCase() };
  }
  function initSortableTables() {
    document.querySelectorAll(".table-wrap table").forEach(table => {
      const thead = table.querySelector("thead");
      const tbody = table.querySelector("tbody");
      if (!thead || !tbody) return;
      const ths = Array.from(thead.querySelectorAll("th"));
      ths.forEach((th, idx) => {
        if (th.colSpan > 1) return;
        th.style.cursor = "pointer";
        th.title = TXT("Klicken zum Sortieren","Click to sort");
        th.addEventListener("click", () => {
          const rows = Array.from(tbody.querySelectorAll("tr"));
          if (!rows.length) return;
          const dir = th.dataset.sortDir === "asc" ? "desc" : "asc";
          ths.forEach(x => delete x.dataset.sortDir);
          th.dataset.sortDir = dir;
          rows.sort((a, b) => {
            const ca = a.children[idx], cb = b.children[idx];
            if (!ca || !cb) return 0;
            const pa = parseSortValue(ca.textContent), pb = parseSortValue(cb.textContent);
            let cmp;
            if (!Number.isNaN(pa.num) && !Number.isNaN(pb.num)) cmp = pa.num - pb.num;
            else cmp = pa.str.localeCompare(pb.str, "de");
            return dir === "asc" ? cmp : -cmp;
          });
          rows.forEach(r => tbody.appendChild(r));
        });
      });
    });
  }
  function initTools() {
    initSortableTables();
    const filter = document.getElementById("bench-filter");
    if (filter) {
      const apply = () => {
        const val = filter.value;
        document.querySelectorAll("tr[data-benchmark-category]").forEach(tr => {
          const cat = tr.getAttribute("data-benchmark-category");
          tr.style.display = (val === "all" || cat === val) ? "" : "none";
        });
      };
      filter.addEventListener("change", apply);
    }
    const ciBox = document.getElementById("toggle-ci");
    if (ciBox) {
      const applyCi = () => document.body.classList.toggle("hide-ci", !ciBox.checked);
      ciBox.addEventListener("change", applyCi); applyCi();
    }
    const fbBox = document.getElementById("toggle-fallback");
    if (fbBox) {
      const applyFb = () => document.body.classList.toggle("dim-fallback", !fbBox.checked);
      fbBox.addEventListener("change", applyFb); applyFb();
    }
    const csvBtn = document.getElementById("csv-export");
    if (csvBtn) {
      csvBtn.addEventListener("click", () => {
        const num = Number(csvBtn.getAttribute("data-series"));
        const ser = S.series.filter(s => s.num === num)[0];
        if (!ser) return;
        const lines = ["benchmark,variant,runs_timing_s,timing_mean_s,timing_median_s,rss_runs_mib,rss_mean_mib,rss_median_mib"];
        const med = xs => { const a = xs.slice().sort((x, y) => x - y); const m = Math.floor(a.length / 2); return a.length % 2 ? a[m] : (a[m - 1] + a[m]) / 2; };
        const mean = xs => xs.reduce((a, b) => a + b, 0) / xs.length;
        BENCH.forEach(b => ser.variants.forEach(v => {
          const ts = (ser.timingsRaw && ser.timingsRaw[v] && ser.timingsRaw[v][b]) || [];
          const rs = (ser.rssRaw && ser.rssRaw[v] && ser.rssRaw[v][b]) || [];
          if (!ts.length && !rs.length) return;
          lines.push([b, v, ts.map(x => Number(x.toPrecision(6))).join(";"), mean(ts).toPrecision(6),
                      med(ts).toPrecision(6), rs.map(x => Number(x.toPrecision(6))).join(";"),
                      mean(rs).toPrecision(6), med(rs).toPrecision(6)].join(","));
        }));
        const blob = new Blob([lines.join("\n") + "\n"], { type: "text/csv;charset=utf-8" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "messreihe-" + String(num).padStart(2, "0") + ".csv";
        document.body.appendChild(a); a.click(); a.remove();
        URL.revokeObjectURL(a.href);
      });
    }
    const scatterSel = document.getElementById("scatter-bench");
    if (scatterSel) {
      const hosts = Array.from(document.querySelectorAll('[data-chart="run-scatter"]'));
      const redraw = () => {
        const ser = S.series.filter(s => s.num === Number(scatterSel.getAttribute("data-series")))[0];
        hosts.forEach(host => {
          host.setAttribute("data-benchmark", scatterSel.value);
          runScatter(host, ser, scatterSel.value, host.getAttribute("data-metric") || "time");
        });
      };
      if (hosts.length) { scatterSel.addEventListener("change", redraw); redraw(); }
    }
    const scalingMetric = document.getElementById("scaling-metric");
    if (scalingMetric) {
      const hosts = Array.from(document.querySelectorAll('[data-chart="scaling"]'));
      if (hosts.length) scalingMetric.addEventListener("change", () => {
        hosts.forEach(host => { host.setAttribute("data-metric", scalingMetric.value); scalingChart(host, scalingMetric.value); });
      });
    }
  }

  /* ---------- Start ---------- */
  function renderAll() {
    document.querySelectorAll("[data-chart]").forEach(host => {
      const kind = host.getAttribute("data-chart");
      const seriesNum = host.getAttribute("data-series");
      const metric = host.getAttribute("data-metric") || "time";
      const data = seriesNum ? S.series.filter(s => s.num === Number(seriesNum))[0] : S;
      try {
        if (kind === "small-multiples") smallMultiples(host, data, metric);
        else if (kind === "sums") sums(host, data);
        else if (kind === "series-boxplot") {
          let stitle = host.getAttribute("data-title") || "";
          if (SITE_EN && data && data.titleEn) stitle = "Measurement series " + String(data.num).padStart(2, "0") + ": " + data.titleEn + " – runtime factor relative to the fastest variant in this group";
          seriesBoxplot(host, data, stitle);
        }
        else if (kind === "development") development(host, data, metric);
        else if (kind === "boxplot") finalBoxplot(host, S.series[S.series.length - 1], host.getAttribute("data-set"));
        else if (kind === "code-lines") codeLines(host, data);
        else if (kind === "run-scatter") runScatter(host, data, host.getAttribute("data-benchmark") || "binarytrees", host.getAttribute("data-metric") || "time");
        else if (kind === "scaling") scalingChart(host, metric);
        else if (kind === "pareto") paretoChart(host);
        else if (kind === "optimization-gain") optimizationGainChart(host);
        else if (kind === "compiler-comparison") compilerComparisonChart(host);
        else if (kind === "goose-compiler-comparison") gooseCompilerChart(host);
        else if (kind === "parallel-scaling") parallelScalingChart(host);
        else if (kind === "break-even") breakEvenChart(host);
        else if (kind === "winner-matrix") winnerMatrixChart(host);
        else if (kind === "ranking-sensitivity") rankingSensitivityChart(host);
        else if (kind === "effort-correlation") effortCorrelationChart(host);
      } catch (err) {
        host.textContent = TXT("Diagramm konnte nicht gezeichnet werden: ","Chart could not be drawn: ") + err;
        if (window.console) console.error(err);
      }
    });
  }
  function initAll() { renderAll(); initTools(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initAll);
  else initAll();
})();

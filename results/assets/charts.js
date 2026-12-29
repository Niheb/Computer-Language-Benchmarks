/* Zeichnet alle Diagramme der Ergebnis-Website als SVG im Browser.
   Datenquelle: window.BENCH_SITE (aus assets/site-data.js). Keine externen Bibliotheken. */
(function () {
  "use strict";
  const S = window.BENCH_SITE;
  if (!S) return;
  const NS = "http://www.w3.org/2000/svg";
  const BENCH = S.benchmarks, VARIANTS = S.variants, LABEL = S.labels,
        SHORT = S.short, COLORS = S.colors, ORIGINALS = new Set(S.originals);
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
    return group === "runtime" ? "Runtime/JIT-Sprachen (Python, JavaScript)" :
           group === "native" ? "Native/kompilierte Sprachen" : "Alle Sprachen";
  }
  function groupShort(group) {
    return group === "runtime" ? "Runtime/JIT" : group === "native" ? "Native" : "Alle";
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
    if (!vs.length) { host.textContent = "Keine Varianten in dieser Gruppe"; return; }
    const all = [];
    for (const v of vs) for (const b of BENCH) all.push(M[v][b]);
    const lo = Math.min.apply(null, all), hi = Math.max.apply(null, all);
    const d0 = lo * 0.55, d1 = hi * 2.9;
    const W = 1500, cols = 3, rows = Math.ceil(BENCH.length / cols);
    const marginL = 96, marginR = 26, gapX = 96, panelTop = 38, panelH = 230, gapY = 16;
    const H = panelTop + rows * (panelH + gapY) + 8;
    const svg = svgRoot(host, W, H, (isTime ? "Laufzeit" : "Peak RSS") + " je Benchmark – " + groupLabel(group));
    text(svg, W / 2, 24, (isTime ? "Laufzeit je Benchmark" : "Peak RSS je Benchmark") + " (Ø aus 5 Läufen) – " + groupLabel(group),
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
        text(g, px - 8, cy, SHORT[v], { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11, fill: "#1b2733" });
        const rect = el("rect", { x: x0, y: cy - bh / 2, width: Math.max(x1 - x0, 0.5), height: bh,
                                  fill: COLORS[v], stroke: "#454545", "stroke-width": 0.6 }, g);
        tip(rect, b + " – " + LABEL[v] + "\n" + (isTime ? "Laufzeit" : "Peak RSS") + ": " +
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
    if (!vs.length) { host.textContent = "Keine Varianten in dieser Gruppe"; return; }
    const W = 1100, rowH = 30, top = 42, bottom = 28;
    const H = top + vs.length * rowH + bottom;
    const svg = svgRoot(host, W, H, "Summen der Laufzeiten und des Speichers – " + groupLabel(group));
    const sum = (metric, v) => BENCH.reduce((a, b) => a + data[metric][v][b], 0);
    const panels = [
      { title: "Summe Ø-Laufzeit [s] – " + groupShort(group), unit: "s", isTime: true,
        values: vs.map(v => ({ v: v, val: sum("time", v) })), fmt: x => x.toFixed(3) },
      { title: "Summe Ø-Peak-RSS [MiB] – " + groupShort(group), unit: "MiB", isTime: false,
        values: vs.map(v => ({ v: v, val: sum("rss", v) })), fmt: x => x.toFixed(1) }
    ];
    panels.forEach((p, pi) => {
      const ox = pi * 565, plotL = ox + 160, plotW = 317, g = el("g", null, svg);
      const sumsLabel = v => ({ python_jit: "Python (JIT)", python_opt: "Python opt (JIT)",
                                javascript: "JavaScript (Node.js)", javascript_opt: "JavaScript opt (Node.js)" }[v] || LABEL[v]);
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
    if (!vs.length) { host.textContent = "Keine Varianten in dieser Gruppe"; return; }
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
      tip(rect, LABEL[v] + "\nQ1 " + st.q1.toFixed(2) + "× · Median " + st.med.toFixed(2) + "× · Q3 " + st.q3.toFixed(2) + "×");
      el("line", { x1: x(st.med), x2: x(st.med), y1: cy - 14, y2: cy + 14, stroke: "#111", "stroke-width": 2.2 }, svg);
      text(svg, left - 10, cy, LABEL[v], { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11.5, fill: "#1b2733" });
      let prev = null, slot = 0;
      const labelled = labelTop(vals, 3, 1.5, 1.42);
      const labelledSet = new Set(labelled.map(o => o.b));
      vals.forEach(o => {
        if (prev !== null && Math.abs(o.f - prev) / o.f < 0.03) slot = (slot + 1) % 5; else slot = 0;
        prev = o.f;
        const px = x(o.f), py = cy + (slot - 2) * 1.4;
        const c = el("circle", { cx: px, cy: py, r: 3.4, fill: "#222", stroke: "#fff", "stroke-width": 0.6 }, svg);
        tip(c, o.b + " – " + LABEL[v] + "\nFaktor " + o.f.toFixed(2) + "×");
        if (labelledSet.has(o.b)) text(svg, px + 6, cy, o.b, { "font-size": 10, fill: "#1b2733" });
      });
    });
    text(svg, W / 2, H - 10, "Laufzeitfaktor zur schnellsten Variante dieser Gruppe (logarithmisch)",
         { "text-anchor": "middle", "font-size": 11.5, fill: "#1b2733" });
  }

  /* ---------- 4. Entwicklung über alle Messreihen (Linien) ---------- */
  function development(host, data, metric) {
    const isTime = metric === "time";
    const group = hostGroup(host);
    const groupVars = filterGroup(VARIANTS, group);
    const refv = host.getAttribute("data-include-ref");
    if (refv && group === "runtime" && groupVars.indexOf(refv) < 0 && VARIANTS.indexOf(refv) >= 0) groupVars.push(refv);
    const labelFor = v => (v === refv && group === "runtime" ? LABEL[v] + " (Referenz)" : LABEL[v]);
    const series = data.series;
    const W = 1100, H = 590, L = 66, R = 26, T = 42, B = 150;
    const svg = svgRoot(host, W, H, (isTime ? "Summe der Laufzeiten" : "Summe des Speichers") + " über alle Messreihen – " + groupLabel(group));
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
    if (!values.length) { host.textContent = "Keine Varianten in dieser Gruppe"; return; }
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
    text(svg, W / 2, 24, (isTime ? "Summe der Ø-Laufzeiten über alle Messreihen" : "Summe des Ø-Peak-RSS über alle Messreihen") + " – " + groupLabel(group),
         { "text-anchor": "middle", "font-size": 18, "font-weight": 700, fill: "#1b2733" });
    text(svg, 16, (T + H - B) / 2, isTime ? "Sekunden (Summe, logarithmisch)" : "MiB (Summe, logarithmisch)",
         { "text-anchor": "middle", "font-size": 11.5, fill: "#1b2733", transform: "rotate(-90 16 " + ((T + H - B) / 2) + ")" });
    series.forEach(s => {
      const tx = xs(s.num);
      text(svg, tx, H - B + 18, s.num + " " + s.short,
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
        tip(c, labelFor(v) + " – Messreihe " + p.num + ": " + p.series.title + "\n" +
            (isTime ? "Summe Ø-Laufzeit" : "Summe Ø-Peak-RSS") + ": " + g4(p.val, 4) + (isTime ? " s" : " MiB"));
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
    const cfgAll = which === "best" ? S.bestBoxplot : S.boxplots[which];
    const group = hostGroup(host);
    const versions = filterGroup(cfgAll.versions, group);
    const refv = host.getAttribute("data-include-ref");
    if (refv === "goose" && group === "runtime" && versions.indexOf("goose_ref") < 0) versions.push("goose_ref");
    if (!versions.length) { host.textContent = "Keine Varianten in dieser Gruppe"; return; }
    const W = 920, H = 625, L = 76, R = 28, T = 46, B = 78;
    const title = cfgAll.title + " – " + groupLabel(group) + (refv === "goose" && group === "runtime" ? " + Goose (Referenz)" : "");
    const svg = svgRoot(host, W, H, title);
    const nameOf = v => v === "goose_ref" ? LABEL["goose"] + " (Referenz)" : (cfgAll.names ? cfgAll.names[cfgAll.versions.indexOf(v)] : LABEL[v]);
    const colorOf = v => v === "goose_ref" ? COLORS["goose"] : (cfgAll.colors ? cfgAll.colors[cfgAll.versions.indexOf(v)] : COLORS[v]);
    const labelOf = v => v === "goose_ref" ? "Goose\nReferenz" : cfgAll.labels[cfgAll.versions.indexOf(v)];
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
        const extra = pk ? "\nGewählt: " + pk[o.b] : "";
        tip(c, o.b + " – " + nameOf(v) + "\nFaktor " + o.f.toFixed(2) + "×" + extra);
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
    const svg = svgRoot(host, W, H, "Codezeilen je Lösung (ohne Leerzeilen)");
    const maxVal = Math.max.apply(null, [].concat.apply([], BENCH.map(b => vs.map(v => lines[v][b]))));
    const totals = {};
    vs.forEach(v => { totals[v] = BENCH.reduce((a, b) => a + lines[v][b], 0); });
    const maxTot = Math.max.apply(null, vs.map(v => totals[v]));

    text(svg, W / 2, 26, "Codezeilen je Lösung (ohne Leerzeilen)",
         { "text-anchor": "middle", "font-size": 19, "font-weight": 700, fill: "#1b2733" });
    text(svg, W / 2, 46, "Nicht-leere Zeilen der Programmquelle je Benchmark und Variante; Summe je Variante unten",
         { "text-anchor": "middle", "font-size": 11.5, fill: "#5d6d7e" });

    // Farbskala
    const defs = el("defs", null, svg);
    const grad = el("linearGradient", { id: "cl-gradient", x1: "0", x2: "1", y1: "0", y2: "0" }, defs);
    [0, 0.25, 0.5, 0.75, 1].forEach(t => el("stop", { offset: (t * 100) + "%", "stop-color": heatColor(t) }, grad));

    // Spaltenbeschriftungen (schräg)
    vs.forEach((v, j) => {
      const cx = left + (j + 0.5) * cellW;
      const lx = cx - cellW * 0.32, ly = top - 8;
      text(svg, lx, ly, SHORT[v], {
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
        tip(rect, b + " – " + LABEL[v] + "\nCodezeilen (ohne Leerzeilen): " + val);
        text(svg, x + cellW / 2, y + cellH / 2 + 4, String(val), {
          "text-anchor": "middle", "font-size": 10.5,
          fill: t > 0.55 ? "#ffffff" : "#1b2733"
        });
      });
    });

    // Summenzeile
    el("line", { x1: left, x2: W - right, y1: sumY - 8, y2: sumY - 8, stroke: "#8a97a6", "stroke-width": 1 }, svg);
    text(svg, left - 10, sumY + sumH / 2, "Summe", {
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
      tip(rect, LABEL[v] + "\nCodezeilen gesamt (ohne Leerzeilen): " + val);
      text(svg, x + cellW / 2, sumY + sumH / 2 + 4, String(val), {
        "text-anchor": "middle", "font-size": 11, "font-weight": 700,
        fill: t * 0.8 > 0.55 ? "#ffffff" : "#1b2733"
      });
    });

    // Legende Farbskala
    const lx = left, ly = H - 42;
    text(svg, lx, ly - 8, "Farbskala: Codezeilen je Benchmark (0 bis " + maxVal + ")",
         { "font-size": 11, fill: "#5d6d7e" });
    el("rect", { x: lx, y: ly, width: 260, height: 10, fill: "url(#cl-gradient)", stroke: "#b6c2cf", "stroke-width": 0.6 }, svg);
    text(svg, lx, ly + 24, "0", { "font-size": 10.5, fill: "#5d6d7e" });
    text(svg, lx + 260, ly + 24, String(maxVal), { "text-anchor": "end", "font-size": 10.5, fill: "#5d6d7e" });
    text(svg, lx + 300, ly + 9, "Summenzeile: eigene Skala (0 bis " + maxTot + "; dunkler = mehr Zeilen insgesamt)",
         { "font-size": 10.5, fill: "#5d6d7e" });
  }

  /* ---------- 7. Einzelwerte (Streudiagramm) ---------- */
  function runScatter(host, data, benchmark, metric) {
    const rawKey = metric === "rss" ? "rssRaw" : "timingsRaw";
    const raw = data[rawKey];
    const group = hostGroup(host);
    const vs = filterGroup(data.variants, group);
    if (!vs.length) { host.textContent = "Keine Varianten in dieser Gruppe"; return; }
    if (!raw || !raw[vs[0]] || !raw[vs[0]][benchmark]) { host.textContent = "Keine Einzelwerte verfügbar"; return; }
    const all = [];
    for (const v of vs) (raw[v][benchmark] || []).forEach(x => all.push(x));
    if (!all.length) { host.textContent = "Keine Einzelwerte"; return; }
    const lo = Math.min.apply(null, all), hi = Math.max.apply(null, all);
    const d0 = lo * 0.8, d1 = hi * 1.25;
    const W = 1250, left = 130, right = 30, top = 40, rowH = 30;
    const H = top + vs.length * rowH + 54;
    const svg = svgRoot(host, W, H, "Einzelwerte " + benchmark);
    text(svg, W / 2, 23, "Einzelwerte " + benchmark + " – " + groupLabel(group) + " – " + (metric === "rss" ? "Peak RSS/PSS [MiB]" : "Laufzeit [s]") + " (log)",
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
      text(svg, left - 10, cy, SHORT[v], { "text-anchor": "end", "dominant-baseline": "middle", "font-size": 11, fill: "#1b2733" });
      const xs = raw[v][benchmark] || [];
      const mean = xs.reduce((a, b) => a + b, 0) / (xs.length || 1);
      el("line", { x1: x(mean), x2: x(mean), y1: cy - 8, y2: cy + 8, stroke: COLORS[v], "stroke-width": 2.2 }, svg);
      xs.forEach((val, k) => {
        const jitter = ((k % 5) - 2) * 1.6;
        const c = el("circle", { cx: x(val), cy: cy + jitter, r: 3.2, fill: COLORS[v],
                                 stroke: "#333", "stroke-width": 0.5, opacity: 0.85 }, svg);
        tip(c, LABEL[v] + " – Lauf " + (k + 1) + ": " + g4(val, 4) + (metric === "rss" ? " MiB" : " s"));
      });
    });
  }

  /* ---------- 8. Skalierung über Eingabegrößen ---------- */
  function scalingChart(host, metric) {
    const sc = S.scaling;
    if (!sc) { host.textContent = "Keine Skalierungsdaten vorhanden"; return; }
    const group = hostGroup(host);
    const benches = S.benchmarks;
    const vs = filterGroup(sc.variants, group);
    const refv = host.getAttribute("data-include-ref");
    if (refv && group === "runtime" && vs.indexOf(refv) < 0 && sc.variants.indexOf(refv) >= 0) vs.push(refv);
    if (!vs.length) { host.textContent = "Keine Skalierungsdaten in dieser Gruppe"; return; }
    const labelFor = v => (v === refv && group === "runtime" ? LABEL[v] + " (Referenz)" : LABEL[v]);
    const defaults = group === "runtime" ? ["python_jit", "python_opt", "javascript", "javascript_opt", refv].filter(Boolean) :
      ["c_opt", "cpp_opt", "rust_opt", "blood", "goose", "goose_opt", "go_opt", "csharp_opt"];
    if (!host._active) host._active = new Set(defaults.filter(v => vs.indexOf(v) >= 0));
    const active = host._active;
    const isTime = metric !== "rss";
    const W = 1500, cols = 2, rows = Math.ceil(benches.length / cols);
    const marginL = 80, marginR = 24, gapX = 70, panelTop = 42, panelH = 240, gapY = 18;
    const H = panelTop + rows * (panelH + gapY) + 92;
    const svg = svgRoot(host, W, H, "Skalierung über Eingabegrößen – " + groupLabel(group));
    text(svg, W / 2, 23, (isTime ? "Skalierung der Laufzeit" : "Skalierung des Speichers") + " über Eingabegrößen – " + groupLabel(group) + " (log-log)",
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
    if (!allVals.length) { host.textContent = "Keine aktiven Varianten"; return; }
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
          tip(c, b + " – " + labelFor(v) + "\ngröße " + p.n + ": " + g4(p.v, 4) + (isTime ? " s" : " MiB"));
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
        th.title = "Klicken zum Sortieren";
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
        else if (kind === "series-boxplot") seriesBoxplot(host, data, host.getAttribute("data-title") || "");
        else if (kind === "development") development(host, data, metric);
        else if (kind === "boxplot") finalBoxplot(host, S.series[S.series.length - 1], host.getAttribute("data-set"));
        else if (kind === "code-lines") codeLines(host, data);
        else if (kind === "run-scatter") runScatter(host, data, host.getAttribute("data-benchmark") || "binarytrees", host.getAttribute("data-metric") || "time");
        else if (kind === "scaling") scalingChart(host, metric);
      } catch (err) {
        host.textContent = "Diagramm konnte nicht gezeichnet werden: " + err;
        if (window.console) console.error(err);
      }
    });
  }
  function initAll() { renderAll(); initTools(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initAll);
  else initAll();
})();

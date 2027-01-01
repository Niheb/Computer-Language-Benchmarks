# Language Benchmark Results – C, C++, Rust, Go, C#, Blood, Goose, Python, JavaScript

**Repository / website:** <https://github.com/Niheb/Computer-Language-Benchmarks/>

Static, bilingual benchmark results website comparing ten standard **Computer Language Benchmarks Game** tasks across nine language ecosystems:

- **C** (GCC)
- **C++** (g++)
- **Rust**
- **Go**
- **C#** (.NET Native AOT)
- **Blood**
- **Goose** (2026.6)
- **Python 3.14** (experimental JIT)
- **JavaScript** (Node.js)

Each language is included in an unoptimized and an optimized version; the reconstructed unoptimized Blood reference (`blood_orig`) is included separately.

## Start the website

Open the HTML files directly in a modern browser – no web server or build step is required.

- **English version:** [`index.en.html`](index.en.html) (identical alias: [`result.en.html`](result.en.html))
- **German version:** [`index.html`](index.html) (identical alias: [`result.html`](result.html))

All pages have a **Deutsch / English** language switcher in the upper-right corner. Keep the `assets/` directory next to the HTML files; styles, the JavaScript chart renderer and raw measurement data are loaded from there.

For **GitHub Pages**, publish this directory as the site root. The German overview (`index.html`) is served by default; the English version is available at `index.en.html`, and the language switcher connects both versions.

## Benchmarks

All variants are measured on the same ten tasks:

`binarytrees`, `fannkuchredux`, `fasta`, `knucleotide`, `mandelbrot`, `nbody`, `pidigits`, `regexredux`, `revcomp`, `spectralnorm`.

## What the site shows

- **14 measurement series** from the baseline measurement through all optimization rounds to the current overall standings
- runtime and peak memory (RSS/PSS) per benchmark, including confidence intervals and individual runs
- output verification via SHA-256
- optimization matrix (original, general, benchmark-specific, fallback)
- compile times, incremental rebuild times, output-token counts, time-to-result and Pareto view
- scaling across input sizes and multicore scaling (1, 2, 4, 6 and 12 logical CPUs)
- compiler comparison (GCC vs. Clang) and Goose source-code vs. compiler comparison
- parallelism efficiency, energy / performance per watt, hardware counters (`perf stat`), thermal behavior, binary size and cold-start latency
- interactive weighted score, significance matrix, equivalence tests (TOST), winner/specialist matrix, ranking sensitivity, correlations, complexity exponents and code-quality/safety profile
- LLM generation benchmark status/harness

The charts are rendered client-side as SVG by `assets/charts.js`; no external chart libraries are used.

## Measurement environment

Measurements were collected on an **AMD Ryzen 5 5500** (6 cores / 12 threads) running Linux. Timings use five runs per benchmark and rotating variant order, with warm-up runs, automatic re-measurement of outliers, and 95 % confidence intervals. The scripts, build tools and benchmark sources are not part of this results-only publication.

## Repository scope

This publication contains only the generated results website:

- `index.html`, `result.html` and the 14 `serie-*.html` pages (German)
- matching `*.en.html` pages (English)
- `assets/` with styles, chart JavaScript, `site-data.js` and raw JSON data under `assets/data/`
- `readme.txt` with quick-start instructions

Links to files outside this folder (for example `../docs/benchmark_results.html`, `../docs/BENUTZERHANDBUCH.html` or source repositories) refer to the full project and may not resolve in this results-only repository.

## Credits and license

The benchmark programs and tasks are based on the [Computer Language Benchmarks Game](https://benchmarksgame-team.pages.debian.net/benchmarksgame/index.html) (3-Clause BSD License). Sources and individual build notes are documented in the full project.

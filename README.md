Benchmark results website, which provides a detailed, reproducible comparison of ten standard Computer Language Benchmarks Game tasks across a broad set of programming languages.
====================================================================================================================================================================================
What the website shows

The site documents 14 measurement series, from the initial baseline measurements through successive optimization rounds to the current overall standings. It covers runtime, peak memory usage (RSS/PSS), output correctness verification (SHA-256), and the effect of optimizations on each benchmark. The data was collected on an AMD Ryzen 5 5500 running Linux, with five runs per benchmark and rotating variant order.

In addition to the per-series result pages, the overview page includes interactive JavaScript charts and tables with:

- runtime and memory comparisons per benchmark, including confidence intervals and individual runs
- development across all measurement series
- optimization potential and an optimization matrix (general vs. benchmark-specific optimizations and fallbacks)
- compile times, incremental rebuild times, output-token counts and time-to-result
- scaling across input sizes and multicore scaling (1, 2, 4, 6 and 12 logical CPUs)
- compiler comparison (GCC vs. Clang) and a dedicated Goose source-code vs. compiler comparison
- energy consumption / performance per watt, hardware counters (perf stat), thermal behavior, binary size and cold-start latency
- an interactive weighted score, significance and equivalence analyses, winner/specialist matrices, ranking sensitivity, correlations, and a code-quality/safety profile

The website is available in German and English, with a language switcher on every page. The English version starts at results/index.en.html (or results/result.en.html). No web server is required to open it; it can be loaded directly in a modern browser.

Languages tested

The comparison includes nine language ecosystems, each with an unoptimized and an optimized version:

- C (GCC)
- C++ (g++)
- Rust
- Go
- C# (.NET Native AOT)
- Blood
- Goose (2026.6)
- Python 3.14 (with experimental JIT enabled)
- JavaScript (Node.js)

For Blood, the reconstructed unoptimized reference version (blood_orig) is also included separately. All variants are tested on the same ten benchmarks: binarytrees, fannkuchredux, fasta, knucleotide, mandelbrot, nbody, pidigits, regexredux, revcomp, and spectralnorm.

The site is intended both as a quick overview for decision-makers and as a detailed technical reference. All raw data, charts, scripts and the full benchmark report are linked from the pages.






Language Benchmark Results - English Version
============================================

To start the English version in your browser, open:

    results/index.en.html

(You can also open results/result.en.html; it is an identical copy of the English
overview page.)

The German version starts at:

    results/index.html

Open the HTML file directly in a modern browser (double-click it or use
File > Open). No web server is required. Keep the results/assets/ directory
next to the HTML files: styles, chart data and the JavaScript chart renderer
are loaded from there.

All result pages have a language switcher in the upper-right corner
("Deutsch" / "English"). The English overview links to the English versions of
all measurement series (serie-*.en.html), the English report
(../benchmark_results.en.html) and the English user manual
(../BENUTZERHANDBUCH.en.html).

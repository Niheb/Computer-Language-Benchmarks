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
(../docs/benchmark_results.en.html) and the English user manual
(../docs/BENUTZERHANDBUCH.en.html).
<<<<<<< HEAD
git add README.md
git rebase --continue
<<<<<<< HEAD
# Language Benchmarks Game – C, Rust, Go, C# and C++ sources

Sources downloaded on 2026-12-27 from the
[Computer Language Benchmarks Game](https://benchmarksgame-team.pages.debian.net/benchmarksgame/index.html)
(25.03 suite, 10 benchmark tasks).

For each task, the fastest listed **C (gcc)** and **Rust** program from the
performance pages was downloaded. On 2026-12-27 the fastest listed **C++ (g++)**,
**Go** and **C# (Native AOT, `naot`)** programs were added the same way, later also
**Python 3** and **JavaScript (Node.js)** (`scripts/fetch_langs.py`); the Benchmarks Game
lists C# only in the Native AOT variant. Files keep the original Benchmarks Game
naming scheme (`<benchmark>.<compiler>-<n>.<ext>`).

- Step-by-step guide to running the measurements yourself: [docs/REPRODUCE.md](docs/REPRODUCE.md)
## Repository layout

- `scripts/` – Python measurement, analysis, plotting, report and website scripts
- `scripts/build/` – build scripts for the individual language variants
- `data/` – raw and derived measurement JSON files, verification data and manifest
- `figures/` – static SVG figures used by the benchmark report
- `docs/` – benchmark report, English user manual, reproduction guide and generated tables
- `results/` – generated static results website (German and English)
- `tests/` – unit and consistency tests
- language source directories (`c/`, `c_opt/`, `cpp/`, `cpp_opt/`, `rust/`, `rust_opt/`, `go/`, `go_opt/`, `csharp/`, `csharp_opt/`, `blood/`, `blood_orig/`, `goose/`, `goose_opt/`, `python/`, `python_opt/`, `javascript/`, `javascript_opt/`)
- `build/`, `bench_inputs/`, `rust_build/`, `rust_opt/target/`, `rust_repo/`, `javascript/node_modules/` – generated/ignored build artifacts and inputs

- Benutzerhandbuch: [docs/BENUTZERHANDBUCH.html](docs/BENUTZERHANDBUCH.html) (AsciiDoc-Quelle: [docs/BENUTZERHANDBUCH.adoc](docs/BENUTZERHANDBUCH.adoc))

- `blood/` – optimized Blood ports (round 3, plus round 4: raw single-pass `knucleotide`, FMA `mandelbrot`, PCRE2 JIT stack in `regexredux`)
- `blood_orig/` – original unoptimized Blood sources before round 1 (reconstructed from the session log and verified against the baseline measurements; see `blood_orig/HERKUNFT.txt`)
- `rust_repo/` – standalone git repository with the Rust programs: `original/` and `optimized/` Cargo workspaces, `build.sh`, README and license
- `c/` – C gcc programs
- `rust/`, `rust_build/`, `rust_opt/` – Rust program sources and the Cargo workspaces used for building them inside this project
- `cpp/`, `go/`, `csharp/` – C++, Go and C# programs (`.cpp`, `.go`, `.cs`)
- `python/` – Python 3 programs (`.py`), measured as variant `python_jit` (CPython 3.14 with experimental JIT); `javascript/` – JavaScript/Node.js programs (`.js`), measured as `javascript`
- `python_opt/`, `javascript_opt/` – optimized versions (variants `python_opt` and `javascript_opt`); changes and fallbacks are listed in `python_opt/README.md` and `javascript_opt/README.md`
- `goose/` – die zehn Benchmarks, neu in Goose 2026.6 geschrieben (Variante `goose`, unoptimierte Original-Implementierung; Build mit `scripts/build/build_goose.sh` nach `build/goose/`; Details in `goose/README.md`)
- `goose_opt/` – optimierte Goose-Programme (Variante `goose_opt`; Build mit `scripts/build/build_goose_opt.sh` über `goose_opt/goose_cc.sh` mit Clang 23.1.7 `-O3 -march=native` nach `build/goose_opt/`; Details in `goose/README.md`)
- `*.notes.txt` – original build command (MAKE), compiler version and command line from the source page
- License: [3-Clause BSD](https://benchmarksgame-team.pages.debian.net/benchmarksgame/license.html)

| Benchmark | C (gcc) | Rust |
|---|---|---|
| Binary Trees | [`c/binarytrees.gcc-2.c`](c/binarytrees.gcc-2.c) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/binarytrees-gcc-2.html)) | [`rust/binarytrees.rust-5.rs`](rust/binarytrees.rust-5.rs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/binarytrees-rust-5.html)) |
| Fannkuch-Redux | [`c/fannkuchredux.gcc-6.c`](c/fannkuchredux.gcc-6.c) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fannkuchredux-gcc-6.html)) | [`rust/fannkuchredux.rust-6.rs`](rust/fannkuchredux.rust-6.rs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fannkuchredux-rust-6.html)) |
| Fasta | [`c/fasta.gcc-3.c`](c/fasta.gcc-3.c) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fasta-gcc-3.html)) | [`rust/fasta.rust-7.rs`](rust/fasta.rust-7.rs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fasta-rust-7.html)) |
| k-Nucleotide | [`c/knucleotide.gcc-1.c`](c/knucleotide.gcc-1.c) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/knucleotide-gcc-1.html)) | [`rust/knucleotide.rust-7.rs`](rust/knucleotide.rust-7.rs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/knucleotide-rust-7.html)) |
| Mandelbrot | [`c/mandelbrot.gcc-6.c`](c/mandelbrot.gcc-6.c) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/mandelbrot-gcc-6.html)) | [`rust/mandelbrot.rust-4.rs`](rust/mandelbrot.rust-4.rs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/mandelbrot-rust-4.html)) |
| N-Body | [`c/nbody.gcc-9.c`](c/nbody.gcc-9.c) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/nbody-gcc-9.html)) | [`rust/nbody.rust-9.rs`](rust/nbody.rust-9.rs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/nbody-rust-9.html)) |
| Pi Digits | [`c/pidigits.gcc-2.c`](c/pidigits.gcc-2.c) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/pidigits-gcc-2.html)) | [`rust/pidigits.rust-4.rs`](rust/pidigits.rust-4.rs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/pidigits-rust-4.html)) |
| Regex-Redux | [`c/regexredux.gcc-5.c`](c/regexredux.gcc-5.c) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/regexredux-gcc-5.html)) | [`rust/regexredux.rust-7.rs`](rust/regexredux.rust-7.rs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/regexredux-rust-7.html)) |
| Reverse-Complement | [`c/revcomp.gcc-7.c`](c/revcomp.gcc-7.c) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/revcomp-gcc-7.html)) | [`rust/revcomp.rust-1.rs`](rust/revcomp.rust-1.rs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/revcomp-rust-1.html)) |
| Spectral-Norm | [`c/spectralnorm.gcc-6.c`](c/spectralnorm.gcc-6.c) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/spectralnorm-gcc-6.html)) | [`rust/spectralnorm.rust-6.rs`](rust/spectralnorm.rust-6.rs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/spectralnorm-rust-6.html)) |

### C++, Go and C#

| Benchmark | C++ (g++) | Go | C# (Native AOT) |
|---|---|---|---|
| binarytrees | [`cpp/binarytrees-gpp-7.cpp`](cpp/binarytrees-gpp-7.cpp) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/binarytrees-gpp-7.html)) | [`go/binarytrees-go-2.go`](go/binarytrees-go-2.go) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/binarytrees-go-2.html)) | [`csharp/binarytrees-csharpaot-2.cs`](csharp/binarytrees-csharpaot-2.cs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/binarytrees-csharpaot-2.html)) |
| fannkuchredux | [`cpp/fannkuchredux-gpp-6.cpp`](cpp/fannkuchredux-gpp-6.cpp) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fannkuchredux-gpp-6.html)) | [`go/fannkuchredux-go-3.go`](go/fannkuchredux-go-3.go) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fannkuchredux-go-3.html)) | [`csharp/fannkuchredux-csharpaot-5.cs`](csharp/fannkuchredux-csharpaot-5.cs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fannkuchredux-csharpaot-5.html)) |
| fasta | [`cpp/fasta-gpp-9.cpp`](cpp/fasta-gpp-9.cpp) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fasta-gpp-9.html)) | [`go/fasta-go-2.go`](go/fasta-go-2.go) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fasta-go-2.html)) | [`csharp/fasta-csharpaot-5.cs`](csharp/fasta-csharpaot-5.cs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fasta-csharpaot-5.html)) |
| knucleotide | [`cpp/knucleotide-gpp-2.cpp`](cpp/knucleotide-gpp-2.cpp) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/knucleotide-gpp-2.html)) | [`go/knucleotide-go-7.go`](go/knucleotide-go-7.go) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/knucleotide-go-7.html)) | [`csharp/knucleotide-csharpaot-1.cs`](csharp/knucleotide-csharpaot-1.cs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/knucleotide-csharpaot-1.html)) |
| mandelbrot | [`cpp/mandelbrot-gpp-4.cpp`](cpp/mandelbrot-gpp-4.cpp) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/mandelbrot-gpp-4.html)) | [`go/mandelbrot-go-4.go`](go/mandelbrot-go-4.go) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/mandelbrot-go-4.html)) | [`csharp/mandelbrot-csharpaot-7.cs`](csharp/mandelbrot-csharpaot-7.cs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/mandelbrot-csharpaot-7.html)) |
| nbody | [`cpp/nbody-gpp-0.cpp`](cpp/nbody-gpp-0.cpp) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/nbody-gpp-0.html)) | [`go/nbody-go-3.go`](go/nbody-go-3.go) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/nbody-go-3.html)) | [`csharp/nbody-csharpaot-9.cs`](csharp/nbody-csharpaot-9.cs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/nbody-csharpaot-9.html)) |
| pidigits | [`cpp/pidigits-gpp-4.cpp`](cpp/pidigits-gpp-4.cpp) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/pidigits-gpp-4.html)) | [`go/pidigits-go-4.go`](go/pidigits-go-4.go) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/pidigits-go-4.html)) | [`csharp/pidigits-csharpaot-6.cs`](csharp/pidigits-csharpaot-6.cs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/pidigits-csharpaot-6.html)) |
| regexredux | [`cpp/regexredux-gpp-6.cpp`](cpp/regexredux-gpp-6.cpp) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/regexredux-gpp-6.html)) | [`go/regexredux-go-5.go`](go/regexredux-go-5.go) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/regexredux-go-5.html)) | [`csharp/regexredux-csharpaot-2.cs`](csharp/regexredux-csharpaot-2.cs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/regexredux-csharpaot-2.html)) |
| revcomp | [`cpp/revcomp-gpp-2.cpp`](cpp/revcomp-gpp-2.cpp) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/revcomp-gpp-2.html)) | [`go/revcomp-go-6.go`](go/revcomp-go-6.go) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/revcomp-go-6.html)) | [`csharp/revcomp-csharpaot-7.cs`](csharp/revcomp-csharpaot-7.cs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/revcomp-csharpaot-7.html)) |
| spectralnorm | [`cpp/spectralnorm-gpp-6.cpp`](cpp/spectralnorm-gpp-6.cpp) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/spectralnorm-gpp-6.html)) | [`go/spectralnorm-go-4.go`](go/spectralnorm-go-4.go) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/spectralnorm-go-4.html)) | [`csharp/spectralnorm-csharpaot-5.cs`](csharp/spectralnorm-csharpaot-5.cs) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/spectralnorm-csharpaot-5.html)) |

Optimized versions of the Python and JavaScript programs are in `python_opt/` and `javascript_opt/`.
They are measured as variants `python_opt` and `javascript_opt`; the changes per benchmark and the cases where
the original was kept (Python `pidigits`, `regexredux`, `revcomp`; JavaScript `fannkuchredux`, `pidigits`)
are listed in `python_opt/README.md` and `javascript_opt/README.md`.

### Python 3 and JavaScript (Node.js)

On 2026-12-27 the fastest listed Python 3 and Node.js (JavaScript) programs were added
to `python/` and `javascript/` with `scripts/fetch_langs.py` (sources plus `.notes.txt`).
They are measured unchanged as variants `python_jit` and `javascript`:

- **Python (`python_jit`)**: CPython 3.14.7 (uv build) with the experimental copy-and-patch
  JIT enabled via `PYTHON_JIT=1`, run with `-OO`. `python_support/run_fork.py` forces
  `multiprocessing` to use `fork` (the Python 3.13 behaviour the programs rely on; Python 3.14
  defaults to `forkserver`). Wrappers are created by `scripts/build/build_python.sh` in `build/python_jit/`.
- **JavaScript (`javascript`)**: Node.js v26.15.0. `pidigits` uses the npm module `mpzjs`
  0.7.1 (see `javascript/package.json`, installed with `npm install` in `javascript/`);
  wrappers are created by `scripts/build/build_javascript.sh` in `build/javascript/`.
  `fasta-node-5.js` is only correct when `stdout` is not a pipe (it reuses its output buffer after
  asynchronous writes); measurements and output checks redirect `stdout` to a file or `/dev/null`.

| Benchmark | Python 3 | JavaScript (Node.js) |
|---|---|---|
| binarytrees | [`python/binarytrees-python3-4.py`](python/binarytrees-python3-4.py) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/binarytrees-python3-4.html)) | [`javascript/binarytrees-node-6.js`](javascript/binarytrees-node-6.js) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/binarytrees-node-6.html)) |
| fannkuchredux | [`python/fannkuchredux-python3-4.py`](python/fannkuchredux-python3-4.py) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fannkuchredux-python3-4.html)) | [`javascript/fannkuchredux-node-5.js`](javascript/fannkuchredux-node-5.js) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fannkuchredux-node-5.html)) |
| fasta | [`python/fasta-python3-5.py`](python/fasta-python3-5.py) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fasta-python3-5.html)) | [`javascript/fasta-node-5.js`](javascript/fasta-node-5.js) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/fasta-node-5.html)) |
| knucleotide | [`python/knucleotide-python3-3.py`](python/knucleotide-python3-3.py) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/knucleotide-python3-3.html)) | [`javascript/knucleotide-node-3.js`](javascript/knucleotide-node-3.js) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/knucleotide-node-3.html)) |
| mandelbrot | [`python/mandelbrot-python3-7.py`](python/mandelbrot-python3-7.py) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/mandelbrot-python3-7.html)) | [`javascript/mandelbrot-node-3.js`](javascript/mandelbrot-node-3.js) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/mandelbrot-node-3.html)) |
| nbody | [`python/nbody-python3-1.py`](python/nbody-python3-1.py) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/nbody-python3-1.html)) | [`javascript/nbody-node-6.js`](javascript/nbody-node-6.js) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/nbody-node-6.html)) |
| pidigits | [`python/pidigits-python3-3.py`](python/pidigits-python3-3.py) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/pidigits-python3-3.html)) | [`javascript/pidigits-node-4.js`](javascript/pidigits-node-4.js) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/pidigits-node-4.html)) |
| regexredux | [`python/regexredux-python3-2.py`](python/regexredux-python3-2.py) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/regexredux-python3-2.html)) | [`javascript/regexredux-node-3.js`](javascript/regexredux-node-3.js) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/regexredux-node-3.html)) |
| revcomp | [`python/revcomp-python3-5.py`](python/revcomp-python3-5.py) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/revcomp-python3-5.html)) | [`javascript/revcomp-node-2.js`](javascript/revcomp-node-2.js) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/revcomp-node-2.html)) |
| spectralnorm | [`python/spectralnorm-python3-4.py`](python/spectralnorm-python3-4.py) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/spectralnorm-python3-4.html)) | [`javascript/spectralnorm-node-6.js`](javascript/spectralnorm-node-6.js) ([source page](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/spectralnorm-node-6.html)) |

## Notes

- The Rust programs use external crates in some cases (e.g. `num_cpus`, `spin`, `regex`); see the source headers / notes and provide them via Cargo when building.
- The C build/run commands are recorded in the matching `.notes.txt` files (they may include flags and `-l` libraries from the original benchmark measurements).
- Some programs are multi-threaded / use unsafe or SIMD-style tricks; the Benchmarks Game flags these with `*` on its pages. These are the fastest measured variants.

## Run arguments (from the original measurement notes)

| Benchmark | C | Rust |
|---|---|---|
| binarytrees | `./binarytrees.gcc-2.gcc_run 21` | `./binarytrees.rust-5.rust_run 21` |
| fannkuchredux | `./fannkuchredux.gcc-6.gcc_run 12` | `./fannkuchredux.rust-6.rust_run 12` |
| fasta | `./fasta.gcc-3.gcc_run 25000000` | `./fasta.rust-7.rust_run 25000000` |
| knucleotide | `./knucleotide.gcc_run 0 < knucleotide-input25000000.txt` | `./knucleotide.rust-7.rust_run 0 < knucleotide-input25000000.txt` |
| mandelbrot | `./mandelbrot.gcc-6.gcc_run 16000` | `./mandelbrot.rust-4.rust_run 16000` |
| nbody | `./nbody.gcc-9.gcc_run 50000000` | `./nbody.rust-9.rust_run 50000000` |
| pidigits | `./pidigits.gcc-2.gcc_run 10000` | `./pidigits.rust-4.rust_run 10000` |
| regexredux | `./regexredux.gcc-5.gcc_run 0 < regexredux-input5000000.txt` | `./regexredux.rust-7.rust_run 0 < regexredux-input5000000.txt` |
| revcomp | `./revcomp.gcc-7.gcc_run 0 < revcomp-input100000001.txt` | `./revcomp.rust_run 0 < revcomp-input100000001.txt` |
| spectralnorm | `./spectralnorm.gcc-6.gcc_run 5500` | `./spectralnorm.rust-6.rust_run 5500` |

Extra dependencies from the original MAKE commands:
- C: `binarytrees` uses APR (`-lapr-1`), `knucleotide` needs `khash.h` via `-IInclude`, `pidigits` uses GMP (`-lgmp`), `regexredux` uses PCRE2 (`-lpcre2-8`), several use OpenMP/pthreads.
- Rust: `fasta` uses `num_cpus`; `knucleotide` uses `futures` + `hashbrown`; `mandelbrot` uses `futures`; see each `.notes.txt` for the exact flags.

## Build scripts

- `scripts/build/build_c.sh` / `scripts/build/build_c_opt.sh` – C original / optimized to `build/c`, `build/c_opt`
- `scripts/build/build_go.sh` – Go to `build/go` (`GOAMD64=v3`, cgo; `regexredux` uses `github.com/GRbit/go-pcre` v1.0.0)
- `scripts/build/build_cpp.sh` – C++ to `build/cpp` (g++, flags from the notes with `-march=native`; needs oneTBB, Boost, PCRE2, GMP)
- `scripts/build/build_go_opt.sh` – optimized Go (`go_opt/`) to `build/go_opt` (`GOEXPERIMENT=simd`, experimental `simd/archsimd`; needs AVX2, GMP, PCRE2)
- `scripts/build/build_cpp_opt.sh` – optimized C++ (`cpp_opt/`) to `build/cpp_opt`
- `scripts/build/build_csharp.sh` – C# (`csharp/`) to `build/csharp` (.NET 10 Native AOT; `knucleotide` uses `DictionarySlim` sources from `csharp_support/`)
- `scripts/build/build_csharp_opt.sh` – optimized C# (`csharp_opt/`) to `build/csharp_opt` (Native AOT; needs AVX2, GMP, PCRE2)
- `scripts/build/build_python.sh` – wrappers for the Python programs (`python/`) in `build/python_jit/` (CPython 3.14 via uv, `PYTHON_JIT=1`, `-OO`, `python_support/run_fork.py` forces `fork`)
- `scripts/build/build_javascript.sh` – wrappers for the Node.js programs (`javascript/`) in `build/javascript/` (`javascript/package.json` uses `mpzjs` 0.7.1; needs libgmp)
- `scripts/build/build_python_opt.sh` / `scripts/build/build_javascript_opt.sh` – wrappers for the optimized versions in `python_opt/` and `javascript_opt/` (built to `build/python_opt/` and `build/javascript_opt/`; measured as variants `python_opt` and `javascript_opt`)
- `scripts/build/build_goose.sh` – baut die Goose-Programme (`goose/*.goose`) mit `goose build --cc gcc` nach `build/goose/` (Variante `goose`)
- `scripts/build/build_goose_opt.sh` – baut die optimierten Goose-Programme (`goose_opt/*.goose`) mit `goose_opt/goose_cc.sh` (Clang 23.1.7, `-O3 -march=native`) nach `build/goose_opt/` (Variante `goose_opt`)

## Incremental measurements

`scripts/run_bench_all.py` (and `scripts/run_bench.py` / `scripts/run_bench_rustopt.py`) no longer re-run every test on every
invocation. For each variant and benchmark a fingerprint is computed by `scripts/bench_cache.py` from:

- the contents of the variant's source and configuration files for that benchmark
  (including build scripts, `Cargo.toml`/`Cargo.lock`, `go.mod`, `package.json`/`package-lock.json`,
  `csharp_support/`, `python_support/run_fork.py`),
- the compiler/interpreter version (gcc/g++, go, dotnet, rustc/cargo, blood, python3.14 including JIT availability, node),
- the versions of the system libraries used by that variant/benchmark: glibc for all; GMP for `pidigits`;
  PCRE2 for `regexredux`; APR, oneTBB and Boost for the relevant C/C++ programs; `mpzjs` for JavaScript `pidigits`.

Only tests whose fingerprint has no cached entry are measured (5 runs); all others keep their previous values
exactly. Fingerprints and per-test status (`cached` / `measured`) are stored in every result JSON under
`fingerprints` and `status`. Use

~~~sh
python3 scripts/run_bench_all.py [out.json] [--force] [--variants NAME[,NAME...]]
~~~

Mit `--variants blood` werden nur die zehn Tests der Variante `blood` gemessen; die übrigen Varianten
bleiben mit ihren bisherigen Werten in der Ergebnisdatei erhalten. `--force --variants blood` erzwingt
dabei einen kompletten neuen Blood-Messlauf (Warmup + 5 bzw. bis zu 15 Läufe) mit den vorhandenen
Binaries aus `build/blood/`. Die Blood-Binaries werden nach Quelländerungen mit
`BLOOD_CPU=native blood build blood_bench.<bench>.main -o build/blood/<bench> --release --opt 3`
(im Verzeichnis `blood/`, auch über `make build`) neu gebaut.

`scripts/run_bench_all.py` performs one unweighted warmup run per new test, extends tests with `max/min > 1.25` up to 15 runs, stores mean/median/stdev/95%-CI under `stats`, and captures stdout SHA-256 during the warmup run, comparing it with the reference hashes in `data/output_verification.json` (`output_sha256` / `output_verified`); environment data (CPU model/temperature/MHz, boost, governor, load, kernel, timestamp, startup overhead) is stored under `environment` (`--no-warmup` / `--no-verify-outputs` disable these). `scripts/run_bench.py` and `scripts/run_bench_rustopt.py` use the same shared `bench_common.run_suite` engine; unit tests for the helpers live in `tests/test_bench_common.py` (run with `python3 -m unittest discover -s tests`). `python_support/measure_tree_rss.py --runs 5` measures aggregate PSS over the process tree for Python multiprocessing tests (`--runs` defaults to 5).

`--force` ignores the cache and measures every test again. Changing one benchmark's source only re-runs that
benchmark/variant; editing a build script or upgrading a compiler/interpreter or a used library re-runs the affected
variant. An unchanged run finishes without executing any benchmark.

## Scaling, compiler comparison, regression checks and reproducibility

- `scripts/run_scaling.py` – measures selected benchmarks over several input sizes (3 runs per size and variant, one warmup, rotating variant order) and writes `data/scaling_results.json` including raw timings, RSS, CPU user/sys times and optional `perf stat` instruction counts at the smallest size. `scripts/plot_scaling.py` creates `figures/scaling_native.svg`, `figures/scaling_runtime.svg` and `docs/scaling_table.adoc` for the report.
- `scripts/build/build_c_clang.sh` / `scripts/build/build_c_clang_opt.sh` – build the C original/optimized sources additionally with Clang (unoptimized `mandelbrot` uses `-fgnu89-inline`); `scripts/run_compiler_comparison.py` compares GCC vs Clang for `c`, `c_clang`, `c_opt` and `c_clang_opt` and writes `data/compiler_comparison.json`; `scripts/plot_compiler.py` creates `figures/compiler_comparison.svg` and `docs/compiler_table.adoc`.
- `scripts/compare_results.py old.json new.json [--metric timings|rss_mib|both] [--threshold 5] [--fail-on-regression]` – compares two result files per variant/benchmark using bootstrap 95 % CIs for the mean difference and flags regressions/improvements outside the CI. `bench_common.compute_stats` additionally stores `bootstrap_ci95_low/high`.
- `scripts/optimization_matrix.py` – classifies every benchmark × variant cell as Original, general optimization, benchmark-specific (`fasta`, `knucleotide`) or fallback and writes `data/optimization_matrix.json` plus `docs/optimization_matrix_table.adoc`. The website uses it for badges, fallback shading and filtering.
- `scripts/write_manifest.py` – writes `data/measurement_manifest.json` and `docs/manifest_table.adoc` with git commit, environment, tool/library versions, SHA-256 of raw data snapshots and a note that exact toolchain versions of historical series 01–13 were not archived separately.
- `scripts/bench_pipeline.py` and `Makefile` – one-command flow: `make bench` (or `python3 scripts/bench_pipeline.py --all`) runs build, measurement, output verification, JIT check, scaling, compiler comparison, Goose compiler comparison, report, website, manifest and unit tests; single stages are available via `make build|measure|verify|jit|scaling|compiler|goose-compare|site|report|manifest|test|check`.
- `scripts/significance.py` – bootstrap 95 % CIs for the goose → goose_opt speedup per benchmark (`data/goose_significance.json`, `docs/goose_significance_table.adoc`).
- `scripts/run_goose_compiler_comparison.py` / `scripts/plot_goose.py` / `scripts/build/build_goose_opt_gcc.sh` – split source-code gains (GCC build of `goose_opt`) from compiler effects (GCC vs Clang) in `data/goose_compiler_comparison.json` / `docs/goose_compiler_table.adoc` / `figures/goose_compiler_comparison.svg`.
- `scripts/verify_all.py` and `make check` – consistency gate: unit tests, output verification, manifest hashes, optimization matrix, required plots and Website/Report files.
- `tests/` – unit tests for `bench_common` and `compare_results` (`python3 -m unittest discover -s tests`).

`bench_common` additionally records CPU user/sys time from `bench_runner` (getrusage), environment data including CPU temperature, MHz, boost, affinity and per-runtime startup overhead, extends tests faster than 50 ms automatically to 15 runs, offers `measure_instructions()` via `perf stat` and detects cgroup-v2 `memory.peak` (not delegated in this environment, so PSS polling remains the fallback). `BENCH_CPU_AFFINITY` can pin runs via `taskset`.

## Results website and code-line statistics

- `scripts/code_lines.py` – counts non-blank source lines per benchmark and variant (comments count, blank lines do not; shared helper files, build wrappers and external libraries are excluded) and writes `data/code_lines.json`; fallbacks use the actually built file. `scripts/run_bench_all.py`, `scripts/run_bench.py` and `scripts/run_bench_rustopt.py` compute these counts on every measurement run and store them in each result JSON under `code_lines` (older result files were backfilled from the current sources).
- `scripts/i18n_site.py` – injects the German/English language switcher (`Deutsch`/`English`) into the result pages, report and manual, and generates the static English pages (`*.en.html`, including `results/index.en.html`, `results/result.en.html`, the series pages, `docs/benchmark_results.en.html` and `docs/BENUTZERHANDBUCH.en.html`) from the German source pages using the translation catalog `data/i18n_en.json` (`--extract` collects source fragments, `--site`/`--docs` or `--all` apply the catalog). `scripts/site_charts.js` translates the chart labels/tooltips on English pages via `document.documentElement.lang`.
- `scripts/build_results_site.py` – builds the static site in `results/` from all `bench_results_*.json`, `data/code_lines.json`, `data/extra_metrics.json`, `data/extended_metrics.json`, the measurement JSONs listed below, `data/scaling_results.json`, `data/compiler_comparison.json`, `data/optimization_matrix.json` and `data/measurement_manifest.json`; writes `results/assets/site-data.js` and `results/result.html` (identical copy of `results/index.html`). Tables are client-side sortable; series pages offer benchmark filter, CI toggle, fallback shading, CSV export and a single-run scatter chart; the overview includes scaling curves, compiler comparison, optimization matrix, manifest and the extended sections (significance matrix, complexity exponents, optimization-gain heatmap, memory efficiency, reliability, toolchain matrix, interactive weighted score, energy and multicore-scaling comboboxes, binary size/cold start, compile breakdown, time-to-result, hardware counters, thermal behaviour, code quality and LLM benchmark status).
- `scripts/site_charts.js` – browser-side chart renderer (plain JavaScript/SVG, no external library); copied to `results/assets/charts.js`
- `results/` – generated website: overview, one page per measurement series, sources/repositories section, raw data copies in `assets/data/`; all diagrams (boxplots, scaling, Pareto, optimization-gain heatmap, compiler and Goose comparison, multicore scaling, code lines, development) are rendered client-side as SVG by `scripts/site_charts.js` from `assets/site-data.js` – the pages contain no `<img>` diagram elements.
- `scripts/plot_code_lines.py` – generates the code-line heatmap `figures/code_lines.svg` for the report from the stored `code_lines` of the overall standings
- `scripts/verify_outputs.py` – checks byte-identical output of variants per benchmark via SHA-256 (stdout redirected to a temp file, including the pipe-sensitive unoptimized JS fasta) and stores hashes in `data/output_verification.json`; supports `--skip-slow-python` and `--force`
- `python_support/check_jit.py` – verifies that Python was started with `PYTHON_JIT=1` and that JIT code pages are created (CPython is built with `--enable-experimental-jit=yes-off`)
- `python_support/verify_jit_benchmarks.py` – checks per optimized Python benchmark whether a JIT code page appears during execution; results in `data/jit_verification.json` (all benchmarks with full benchmark arguments; 9/10 programs yes, `knucleotide` no)
- `python_support/measure_tree_rss.py` – measures aggregate PSS over the process tree for Python multiprocessing benchmarks (`--runs 5`, five runs per test); results in `data/rss_tree_verification.json` and are used for the RSS values of those tests
- `docs/benchmark_results.adoc` / `docs/benchmark_results.html` – report (currently Rev. 16.6) including the code-line heatmap/table and notes on RSS/PSS measurement, measurement spread, JIT verification and benchmark-specific optimizations

## Extended analyses and additional measurements

The following scripts produce the extended metrics shown on the website (section **Erweitert**, anchors
`#signifikanz_matrix`, `#komplexitaet`, `#optimierungsgewinn`, `#speichereffizienz`,
`#zuverlaessigkeit`, `#toolchain`, `#gewichteter_score`, `#energie`, `#skalierung_threads`,
`#binarymetriken`, `#compile_breakdown`, `#time_to_result`, `#hardwarezaehler`, `#thermik`,
`#codequalitaet`, `#llm_benchmark`) and in `docs/benchmark_results.html`:

- `scripts/compute_extra_metrics.py` – stability/significance summaries and embeds the multi-test `data/parallelism.json` (`data/extra_metrics.json`).
- `scripts/compute_extended_metrics.py` – significance matrix (bootstrap 95 % CI, 1500 resamples), empirical complexity exponents from `data/scaling_results.json`, performance per memory, reliability/verification summary, toolchain/dependency matrix, time-to-result and code-quality/safety profile (`data/extended_metrics.json`).
- `scripts/compute_insights.py` – key-statement headlines, break-even/amortisation of compile time over N benchmark runs (clean and incremental), per-benchmark winner/specialist matrix, ranking sensitivity (scenarios plus 20,000 Monte-Carlo weightings), Spearman correlations and effort/safety profile (performance per token/code line) and TOST equivalence tests for the top group (5 % margin) (`data/insights.json`).
  `scripts/write_insights_adoc.py` writes the matching report section `docs/insights_section.adoc` (included in `docs/benchmark_results.adoc`); `scripts/refresh_adoc_sections.py` refreshes the data-driven tables in the report after measurement updates.
- `scripts/plot_optimization_gain.py` – heatmap of optimized/unoptimized speedup per benchmark and language (`figures/optimization_gain.svg`).
- `scripts/measure_binary_metrics.py` – binary size, external shared libraries (`ldd`) and cold-start latency (`pidigits 1`, median of 3 runs) (`data/binary_metrics.json`).
- `scripts/measure_compile_breakdown.py` – clean compile time per benchmark for the optimized variants (Rust from `cargo build --timings`, others from individual build calls) plus incremental rebuild time for `binarytrees` after touching the source (`data/compile_breakdown.json`).
- `scripts/measure_hw_counters.py` – `perf stat` hardware counters (`instructions:u`, `cycles:u`, `branches:u`, `branch-misses:u`, `cache-references:u`, `cache-misses:u`) for all ten benchmarks and the seven optimized compiled variants (2 runs per cell, median); `binarytrees` additionally keeps the unoptimized variants from the first single-run measurement (`data/hw_counters.json`, multi-test structure with `tests` → `benchmarks.<test>.variants`).
- `scripts/measure_thermal.py` – sustained-load behaviour: three consecutive `fannkuchredux` runs per optimized variant with temperature (k10temp) and CPU-MHz sampling (`data/thermal_results.json`).
- `scripts/run_llm_benchmark.py` – Ollama-based LLM code-generation benchmark measuring `eval_count` output tokens, generation time, compile/run time and SHA-256 output verification (`data/llm_results.json`). Without `--run` it only writes a `pending` status (the current file is pending because the local 27B model did not answer within 30 s); start a real run with e.g. `python3 scripts/run_llm_benchmark.py --run --model qwen3.8:27b --benchmarks fannkuchredux --languages c,python,javascript --trials 1`.
- `scripts/measure_parallelism.py` – measures parallel speedup for six selectable tests (`binarytrees`, `fasta`, `knucleotide`, `pidigits`, `regexredux`, `revcomp`) and writes `data/parallelism.json` (structure `tests` + nested `benchmarks.<test>.variants`).
- `scripts/measure_parallel_scaling.py` – multicore scaling of the seven optimized compiled variants at 1, 2, 4, 6 and 12 logical CPUs (CPU affinity via `taskset` and runtime thread limits) for `binarytrees`, `mandelbrot`, `spectralnorm`, `knucleotide` and `revcomp`, 2 runs per level, median (`data/parallel_scaling.json`); `scripts/plot_parallel_scaling.py` writes `figures/parallel_scaling_binarytrees.svg` for the report (further test names can be passed as arguments).
- `scripts/measure_energy.py` – RAPL package energy and performance per watt per test (`--tests binarytrees,mandelbrot,...`), 2 runs, median (`data/energy_results.json`, multi-test structure). `energy_uj` is only readable as root; without root the script records `available: false` and the website shows a note instead of estimated values. The checked-in file contains real data for `binarytrees` only; further tests require `sudo python3 scripts/measure_energy.py --tests ... && python3 scripts/bench_pipeline.py --site`.
- `scripts/measure_compile_times.py` – compile-time median per variant (`data/compile_times.json`); `scripts/measure_output_tokens.py` – output-token counts (`data/output_tokens.json`); `scripts/plot_pareto.py` – performance/memory Pareto chart (`figures/pareto.svg`); `scripts/measure_parallel_scaling.py`/`scripts/plot_parallel_scaling.py` and `scripts/extended_site.py` render these blocks inside the generated website (interactive sliders for the weighted score, comboboxes for parallelism, scaling and energy tests).

## Repositories and recovered sources

- `rust_repo/` – own git repository (`main` branch) with `original/` and `optimized/` Rust workspaces; build with `rust_repo/build.sh`
- `blood_orig/` – unoptimized Blood sources as measured in `data/bench_results_baseline.json` (reconstructed from the session transcript after the optimization rounds had overwritten `blood/`; validated by rebuilding and comparing outputs and timings with the baseline)
=======
=======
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






>>>>>>> 0c8fb85 (Enhance README with benchmark results and details)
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
(../docs/benchmark_results.en.html) and the English user manual
(../docs/BENUTZERHANDBUCH.en.html).
>>>>>>> a2e685e (Add README content for language benchmark results)

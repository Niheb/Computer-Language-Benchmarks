# Running the Measurements Yourself

This guide describes which scripts to run on your own machine to re-collect the benchmark data and regenerate the results website (`results/`) and report (`benchmark_results.html`).

All commands are run from the project root directory.

## Quick start

Once all tools and libraries are installed and configured, the core measurement run is:

```bash
export RUSTFLAGS="-C target-cpu=native"
make bench
# or:
python3 bench_pipeline.py --all
```

This builds all variants, measures the ten benchmarks, verifies the outputs, checks JIT, runs the scaling and compiler measurements, and regenerates the manifest, report, website, and tests.

Note: the extended measurements (compile times, energy, hardware counters, thermal behavior, parallelism, multicore scaling, binary metrics, compile breakdown, LLM benchmark) are **not** all included in `make bench`. Run the steps below individually for those.

## 1. Prerequisites

Required:

- Linux with the usual Benchmarks Game toolchain
- C/C++: `gcc`, `g++`, `clang`
- Rust: `rustc`, `cargo`
- Go: `go`
- C#: `.NET SDK` with Native AOT support
- Blood: `blood` in `PATH` (tested with 0.0.30)
- Goose: `goose` in `PATH` (2026.6)
- Python: CPython 3.14 with experimental JIT; the default path is configured in `bench_common.py` (`PYTHON_JIT = "/home/niheb/.local/bin/python3.14"`) and may need to be adjusted on your machine
- JavaScript: `node`, `npm`
- System libraries: glibc, GMP (`libgmp`), PCRE2 (`libpcre2-8`), APR, oneTBB, Boost
- optional: `perf` for hardware counters, `asciidoctor` for the report
- for energy measurements: root privileges (the RAPL files `energy_uj` are readable only by `root`)

Rust must be built with native CPU optimization for reproducible performance:

```bash
export RUSTFLAGS="-C target-cpu=native"
```

## 2. Build the variants

```bash
export RUSTFLAGS="-C target-cpu=native"
make build
# equivalent to:
python3 bench_pipeline.py --build
```

The build scripts (`build_*.sh`) place the binaries under `build/<variant>/<benchmark>`. Blood is built in the Blood project directory; Rust is built in `rust_build/` and `rust_opt/`.

## 3. Main measurement

The central measurement across all variants and benchmarks:

```bash
make measure
# equivalent to:
python3 run_bench_all.py bench_results_python_js_opt.json
```

Options:

```bash
python3 run_bench_all.py bench_results_python_js_opt.json --force
python3 run_bench_all.py bench_results_python_js_opt.json --variants blood
python3 run_bench_all.py bench_results_python_js_opt.json --force --variants blood,blood_orig
```

Notes:

- Without `--force`, the run is incremental using fingerprints from sources, toolchain versions, and library versions (`bench_cache.py`); unchanged tests are skipped.
- Each test has one warm-up run and five scored runs; outliers (`max/min > 1.25`) are automatically re-measured up to 15 times.
- The results are written to `bench_results_python_js_opt.json`.
- Do not run measurements concurrently; keep the machine otherwise idle.

## 4. Verify outputs

```bash
make verify
# equivalent to:
python3 verify_outputs.py --force
```

Checks byte-identical outputs via SHA-256 and writes `output_verification.json`.

## 5. JIT verification (Python)

```bash
make jit
# equivalent to:
python3 python_support/verify_jit_benchmarks.py
```

Writes `jit_verification.json`.

## 6. Scaling, compiler comparison, and Goose comparison

```bash
make scaling          # run_scaling.py + plot_scaling.py
make compiler         # run_compiler_comparison.py + plot_compiler.py
make goose-compare    # build Goose with GCC + comparison + significance.py
```

Results:

- `scaling_results.json`, `scaling_native.svg`, `scaling_runtime.svg`, `scaling_table.adoc`
- `compiler_comparison.json`, `compiler_comparison.svg`, `compiler_table.adoc`
- `goose_compiler_comparison.json`, `goose_compiler_comparison.svg`, `goose_compiler_table.adoc`
- `goose_significance.json`, `goose_significance_table.adoc`

## 7. Extended measurements

These scripts supplement the data used by the “Advanced”, “Key findings”, and insight sections:

| Measurement | Command | Output |
|---|---|---|
| Compile times | `python3 measure_compile_times.py --runs 2` | `compile_times.json` |
| Output tokens | `python3 measure_output_tokens.py` | `output_tokens.json` |
| Binary size/cold start | `python3 measure_binary_metrics.py` | `binary_metrics.json` |
| Compile breakdown/rebuild | `python3 measure_compile_breakdown.py` | `compile_breakdown.json` |
| Parallelism | `python3 measure_parallelism.py` | `parallelism.json` |
| Multicore scaling | `python3 measure_parallel_scaling.py --tests binarytrees,mandelbrot,spectralnorm,knucleotide,revcomp` | `parallel_scaling.json` |
| Hardware counters | `python3 measure_hw_counters.py --tests all --runs 2` | `hw_counters.json` |
| Thermal/sustained load | `python3 measure_thermal.py` | `thermal_results.json` |
| Energy/performance per watt | `sudo python3 measure_energy.py --tests binarytrees,mandelbrot` | `energy_results.json` |
| LLM generation benchmark | `python3 run_llm_benchmark.py --run --model qwen3.8:27b --benchmarks fannkuchredux --languages c,python,javascript` | `llm_results.json` |
| Derived metrics | `python3 compute_extra_metrics.py` and `python3 compute_extended_metrics.py` | `extra_metrics.json`, `extended_metrics.json` |
| Key findings/analyses | `python3 compute_insights.py` | `insights.json` |

Notes:

- **Energy:** Without root privileges, `energy_results.json` is not overwritten if real data already exists. Existing tests are preserved when additional tests are added.
- **Hardware counters:** By default, all ten benchmarks are measured for the seven optimized compiled variants (2 runs, median); `binarytrees` additionally contains the unoptimized variants.
- **LLM benchmark:** Requires a reachable Ollama model; without `--run`, only a `pending` status is written.
- **Separate Blood reference:** To measure the unoptimized Blood reference separately: `python3 run_blood_orig.py` → `blood_orig_0030_results.json`.

## 8. Generate charts, report, and website

```bash
python3 plot_boxplot.py
python3 plot_code_lines.py
python3 plot_scaling.py
python3 plot_compiler.py
python3 plot_goose.py
python3 plot_optimization_gain.py
python3 plot_parallel_scaling.py
python3 plot_pareto.py

python3 write_insights_adoc.py
python3 refresh_adoc_sections.py
asciidoctor -v benchmark_results.adoc -o benchmark_results.html

python3 bench_pipeline.py --manifest
python3 bench_pipeline.py --site
```

The website is then written to `results/`:

- German: `results/index.html` and `results/result.html`
- English: `results/index.en.html` and `results/result.en.html`

The report is written to `benchmark_results.html`, with the English version at `benchmark_results.en.html`. For the user manual:

```bash
asciidoctor BENUTZERHANDBUCH.adoc -o BENUTZERHANDBUCH.html
python3 i18n_site.py --docs
```

If you add new German text and want to update the English pages:

```bash
python3 i18n_site.py --extract
# add new entries to i18n_en.json
python3 i18n_site.py --all
```

## 9. Verification

```bash
make check
# equivalent to:
python3 -m unittest discover -s tests -v
python3 verify_all.py
```

`verify_all.py` checks output verification, manifest hashes, charts, report, and website.

## Important result files

Key files in the project root directory:

- `bench_results_python_js_opt.json` – main measurement series 14 (all variants)
- `bench_results_baseline.json` … `bench_results_*.json` – historical measurement series 01–13
- `blood_orig_0030_results.json` – separate unoptimized Blood reference
- `output_verification.json` – SHA-256 verification
- `compile_times.json`, `output_tokens.json`, `parallelism.json`, `parallel_scaling.json`, `energy_results.json`, `binary_metrics.json`, `compile_breakdown.json`, `hw_counters.json`, `thermal_results.json`, `llm_results.json`
- `extended_metrics.json`, `extra_metrics.json`, `insights.json`
- `measurement_manifest.json` – toolchain, environment, and checksum data
- `results/` – generated static website (German/English)
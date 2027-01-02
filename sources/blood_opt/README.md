# Blood benchmark implementations

Ports of the Rust sources in `../rust/<bench>/<bench>.rs` to Blood, parallelized and
vectorized like the Rust versions where Blood supports it.

| Benchmark | Entry | Default argument | Input | Implementation |
|---|---|---|---|---|
| binarytrees | `blood_bench.binarytrees.main` | 10 | – | parallel depths + parallel work chunks (`par_map`), lowest three tree levels inlined |
| fannkuchredux | `blood_bench.fannkuchredux.main` | 7 | – | parallel work blocks + SIMD `u8x16` kernel (as in the C program) |
| fasta | `blood_bench.fasta.main` | 1000 | – | LCG period (139968) generated once per distribution, SIMD `u32x8` pick, cycle blocks written repeatedly |
| knucleotide | `blood_bench.knucleotide.main` | – | FASTA on stdin | parallel single pass over raw input (64 chunks via `par_map`, newlines skipped, no intermediate copy) for 1-/2-mers and all queries |
| mandelbrot | `blood_bench.mandelbrot.main` | 200 | – | parallel rows + 8-wide SIMD (two `f64x4`), FMA steps like the optimized C#/Rust kernels |
| nbody | `blood_bench.nbody.main` | 1000 | – | single-threaded, `f64x4` SIMD |
| pidigits | `blood_bench.pidigits.main` | 27 | – | single-threaded, GMP via FFI (like Rust's `rug`) |
| regexredux | `blood_bench.regexredux.main` | – | FASTA on stdin | concurrent replacement + parallel pattern counts, PCRE2 JIT via FFI with match context and dedicated JIT stack |
| revcomp | `blood_bench.revcomp.main` | – | FASTA on stdin | parallel chunks per sequence + SIMD `u8x32` reverse/complement |
| spectralnorm | `blood_bench.spectralnorm.main` | 100 | – | parallel output chunks + `f64x4` SIMD |

## Run

```sh
cd lang_bench/blood
blood check
blood lint
blood run blood_bench.fasta.main -- 1000
blood run blood_bench.knucleotide.main < input.fasta
blood run --release blood_bench.mandelbrot.main -- 200
# PoolTasks width (default: CPU count); fasta caps at 2 like the Rust version
BLOOD_THREADS=4 blood run --release blood_bench.fannkuchredux.main -- 12
```

The package links the system libraries `libgmp` and `libpcre2-8` (see `ffi` in
`package.blood`), so every binary of the package needs them at run time.
`common.blood` holds shared stdin/buffer helpers.

## Notes

- Parallelism uses `std.tasks.PoolTasks` (`par_map`, `par_for_chunks_mut`,
  scoped `fork` + `std.sync.Shared/Mutex`). SIMD uses `std.simd` (`u8x16`,
  `u32x4`, `f64x2`, `f64x4`).
- `pidigits` and `nbody` are single-threaded in Rust too; `pidigits` keeps the
  same Gibbons spigot algorithm on GMP. `regexredux` calls the same PCRE2 JIT
  functions as the Rust version.
- Outputs were compared against the C/Python/Rust-equivalent references:
  binarytrees (n=10/14), fannkuchredux (n=7/10/12 vs C), fasta (n=1000/100000,
  byte-exact vs C, incl. `BLOOD_THREADS=1`), knucleotide (exact), mandelbrot
  (n=200, byte-exact vs C), nbody (n=1000), pidigits (n=1000/10000, byte-exact
  vs C/GMP), regexredux (exact), revcomp (small and ~600 KB input, byte-exact),
  spectralnorm (n=100/1000 vs C).

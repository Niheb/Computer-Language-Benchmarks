# Blood benchmark implementations

Ports of the Rust sources in `../rust/<bench>/<bench>.rs` to Blood, parallelized and
vectorized like the Rust versions where Blood supports it.

| Benchmark | Entry | Default argument | Input | Implementation |
|---|---|---|---|---|
| binarytrees | `blood_bench.binarytrees.main` | 10 | – | parallel depths + parallel work chunks (`par_map`) |
| fannkuchredux | `blood_bench.fannkuchredux.main` | 7 | – | parallel work blocks + SIMD `u8x16` swizzle |
| fasta | `blood_bench.fasta.main` | 1000 | – | 2 pool threads with shared RNG/output handshake + SIMD `u32x4` pick |
| knucleotide | `blood_bench.knucleotide.main` | – | FASTA on stdin | 7 frequency maps in parallel (`par_map`) |
| mandelbrot | `blood_bench.mandelbrot.main` | 200 | – | parallel rows + 8-wide SIMD (two `f64x4`) |
| nbody | `blood_bench.nbody.main` | 1000 | – | single-threaded, `f64x4` SIMD |
| pidigits | `blood_bench.pidigits.main` | 27 | – | single-threaded, `std.bigint.BigInt` |
| regexredux | `blood_bench.regexredux.main` | – | FASTA on stdin | concurrent replacement + parallel pattern counts, `pkg/regex` |
| revcomp | `blood_bench.revcomp.main` | – | FASTA on stdin | parallel chunks per sequence + SIMD `u8x16` reverse/complement |
| spectralnorm | `blood_bench.spectralnorm.main` | 100 | – | parallel output chunks + `f64x2` SIMD |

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

The package depends on Blood's `regex` package (`package.blood` / `package.lock`).
`common.blood` holds shared stdin/buffer helpers.

## Notes

- Parallelism uses `std.tasks.PoolTasks` (`par_map`, `par_for_chunks_mut`,
  scoped `fork` + `std.sync.Shared/Mutex`). SIMD uses `std.simd` (`u8x16`,
  `u32x4`, `f64x2`, `f64x4`).
- `pidigits` and `nbody` are single-threaded in Rust too; `pidigits` keeps the
  same Gibbons spigot algorithm on Blood's `BigInt`. `regexredux` uses Blood's
  `regex` package (`Matcher.find_bytes_at`) instead of PCRE2 JIT.
- Outputs were compared against the C/Python/Rust-equivalent references:
  binarytrees (n=10/14), fannkuchredux (n=7/10/12 vs C), fasta (n=1000/100000,
  byte-exact vs C, incl. `BLOOD_THREADS=1`), knucleotide (exact), mandelbrot
  (n=200, byte-exact vs C), nbody (n=1000), pidigits (n=1000/10000, byte-exact
  vs C/GMP), regexredux (exact), revcomp (small and ~600 KB input, byte-exact),
  spectralnorm (n=100/1000 vs C).

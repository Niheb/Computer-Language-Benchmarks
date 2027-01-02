# Goose 2026.6 benchmarks

The ten Benchmarks Game programs in this directory are written in Goose 2026.6
(compiler v2026.6, runtime 7dae532b125a) and measured as the unoptimized variant
`goose`.

- `binarytrees.goose`, `fannkuchredux.goose`, `fasta.goose`, `knucleotide.goose`,
  `mandelbrot.goose`, `nbody.goose`, `pidigits.goose`, `regexredux.goose`,
  `revcomp.goose`, `spectralnorm.goose`
- Build all: `sh build_goose.sh` (uses `goose build --cc gcc`, output in `build/goose/`).
- All programs are original sequential implementations in Goose, using the standard
  library modules `std`, `math`, `os` and (for regexredux) `regex`; `pidigits`
  uses a small pure-Goose big-integer implementation.
- Outputs are byte-identical with the other variants and verified in `output_verification.json`.

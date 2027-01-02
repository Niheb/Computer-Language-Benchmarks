#!/bin/sh
# Baut die optimierten Goose-Programme zusaetzlich mit GCC (Vergleichsbau).
set -e
cd "$(dirname "$0")/../.."
ROOT="$(pwd)"
CCWRAP="$ROOT/sources/goose_opt/goose_cc_gcc.sh"
mkdir -p build/goose_opt_gcc
for b in binarytrees fannkuchredux fasta knucleotide mandelbrot nbody pidigits regexredux revcomp spectralnorm; do
    echo "== $b"
    goose build "sources/goose_opt/$b.goose" -o "build/goose_opt_gcc/$b" --cc "$CCWRAP"
done

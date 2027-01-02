#!/bin/sh
# Baut die optimierten Goose-Programme aus sources/goose_opt/ nach build/goose_opt/.
set -e
cd "$(dirname "$0")/../.."
ROOT="$(pwd)"
CCWRAP="$ROOT/sources/goose_opt/goose_cc.sh"
mkdir -p build/goose_opt
for b in binarytrees fannkuchredux fasta knucleotide mandelbrot nbody pidigits regexredux revcomp spectralnorm; do
    echo "== $b"
    goose build "sources/goose_opt/$b.goose" -o "build/goose_opt/$b" --cc "$CCWRAP"
done

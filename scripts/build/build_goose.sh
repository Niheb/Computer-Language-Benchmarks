#!/bin/sh
# Baut die Goose-Programme aus sources/goose/ nach build/goose/.
set -e
cd "$(dirname "$0")/../.."
mkdir -p build/goose
for b in binarytrees fannkuchredux fasta knucleotide mandelbrot nbody pidigits regexredux revcomp spectralnorm; do
    echo "== $b"
    goose build "sources/goose/$b.goose" -o "build/goose/$b" --cc gcc
done

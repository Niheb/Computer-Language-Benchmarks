#!/bin/sh
# Baut die optimierten Go-Programme aus go_opt/.
# simd/archsimd ist in Go 1.27 noch experimentell und braucht GOEXPERIMENT=simd.
set -e
cd "$(dirname "$0")/../.."
mkdir -p build/go_opt
export GOAMD64=${GOAMD64:-v3} GOTOOLCHAIN=local CGO_ENABLED=1 GOEXPERIMENT=simd
# pidigits: keine Verbesserung gefunden, daher das unveränderte Original.
echo "== pidigits"
go build -o build/go_opt/pidigits go/pidigits-go-4.go
cd go_opt
for name in binarytrees fannkuchredux fasta knucleotide mandelbrot nbody regexredux revcomp spectralnorm; do
  echo "== $name"
  go build -o "../build/go_opt/$name" "./$name"
done

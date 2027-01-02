#!/bin/sh
# Baut die optimierten C-Programme zusaetzlich mit Clang (Compilervergleich).
set -e
cd "$(dirname "$0")/../.."
mkdir -p build/c_clang_opt
FLAGS="-pipe -Wall -O3 -fomit-frame-pointer -march=native -flto"
cc() { name=$1; shift; echo "== $name"; clang $FLAGS "sources/c_opt/$name.c" -o "build/c_clang_opt/$name" "$@"; }
cc binarytrees   -fopenmp
cc fannkuchredux -pthread
cc fasta
cc knucleotide   -fopenmp
cc mandelbrot    -mno-fma -fno-finite-math-only -fopenmp
cc nbody         -lm
cc pidigits      -lgmp
cc regexredux    -fopenmp -lpcre2-8
cc revcomp       -pthread
cc spectralnorm  -fopenmp -lm

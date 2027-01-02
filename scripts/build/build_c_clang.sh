#!/bin/sh
# Baut die unoptimierten C-Programme zusaetzlich mit Clang (Compilervergleich).
set -e
cd "$(dirname "$0")/../.."
mkdir -p build/c_clang
FLAGS="-pipe -Wall -O3 -fomit-frame-pointer -march=native"
cc() { name=$1; src=$2; shift 2; echo "== $name"; clang $FLAGS "sources/c/$src" -o "build/c_clang/$name" "$@"; }
cc binarytrees   binarytrees.c   -fopenmp $(pkg-config --cflags --libs apr-1)
cc fannkuchredux fannkuchredux.c -pthread
cc fasta         fasta.c
cc knucleotide   knucleotide.c   -fopenmp -Isources/c/include
echo "== mandelbrot"; sed '1{/^$/d}' sources/c/mandelbrot.c | sed '1s/^\xEF\xBB\xBF//' > build/c_clang/mandelbrot.c
clang $FLAGS -fgnu89-inline -mno-fma -fno-finite-math-only -fopenmp build/c_clang/mandelbrot.c -o build/c_clang/mandelbrot
cc nbody         nbody.c         -lm
cc pidigits      pidigits.c      -lgmp
cc regexredux    regexredux.c    -fopenmp -lpcre2-8
cc revcomp       revcomp.c       -pthread
cc spectralnorm  spectralnorm.c  -fopenmp -lm

#!/bin/sh
# Baut die unoptimierten C-Programme zusaetzlich mit Clang (Compilervergleich).
set -e
cd "$(dirname "$0")/../.."
mkdir -p build/c_clang
FLAGS="-pipe -Wall -O3 -fomit-frame-pointer -march=native"
cc() { name=$1; src=$2; shift 2; echo "== $name"; clang $FLAGS "c/$src" -o "build/c_clang/$name" "$@"; }
cc binarytrees   binarytrees.gcc-2.c   -fopenmp $(pkg-config --cflags --libs apr-1)
cc fannkuchredux fannkuchredux.gcc-6.c -pthread
cc fasta         fasta.gcc-3.c
cc knucleotide   knucleotide.gcc-1.c   -fopenmp -Ic/include
echo "== mandelbrot"; sed '1{/^$/d}' c/mandelbrot.gcc-6.c | sed '1s/^\xEF\xBB\xBF//' > build/c_clang/mandelbrot.c
clang $FLAGS -fgnu89-inline -mno-fma -fno-finite-math-only -fopenmp build/c_clang/mandelbrot.c -o build/c_clang/mandelbrot
cc nbody         nbody.gcc-9.c         -lm
cc pidigits      pidigits.gcc-2.c      -lgmp
cc regexredux    regexredux.gcc-5.c    -fopenmp -lpcre2-8
cc revcomp       revcomp.gcc-7.c       -pthread
cc spectralnorm  spectralnorm.gcc-6.c  -fopenmp -lm

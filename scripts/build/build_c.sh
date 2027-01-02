#!/bin/sh
# Baut die C-Programme mit den Flags aus c/*.notes.txt, aber mit -march=native.
set -e
cd "$(dirname "$0")/../.."
mkdir -p build/c
FLAGS="-pipe -Wall -O3 -fomit-frame-pointer -march=native"
cc() { name=$1; src=$2; shift 2; echo "== $name"; gcc $FLAGS "sources/c/$src" -o "build/c/$name" "$@"; }
cc binarytrees   binarytrees.c   -fopenmp $(pkg-config --cflags --libs apr-1)
cc fannkuchredux fannkuchredux.c -pthread
cc fasta         fasta.c
cc knucleotide   knucleotide.c   -fopenmp -Isources/c/include
# Die heruntergeladene Datei beginnt mit Leerzeile und BOM; nur die Kopie wird bereinigt.
echo "== mandelbrot"; sed '1{/^$/d}' sources/c/mandelbrot.c | sed '1s/^\xEF\xBB\xBF//' > build/c/mandelbrot.c
gcc $FLAGS -mno-fma -fno-finite-math-only -fopenmp build/c/mandelbrot.c -o build/c/mandelbrot
cc nbody         nbody.c         -lm
cc pidigits      pidigits.c      -lgmp
cc regexredux    regexredux.c    -fopenmp -lpcre2-8
cc revcomp       revcomp.c       -pthread
cc spectralnorm  spectralnorm.c  -fopenmp -lm

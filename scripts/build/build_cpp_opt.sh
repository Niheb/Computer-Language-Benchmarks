#!/bin/sh
# Baut die optimierten C++-Programme aus sources/cpp_opt/.
set -e
cd "$(dirname "$0")/../.."
mkdir -p build/cpp_opt
G="g++ -pipe -O3 -fomit-frame-pointer -march=native -flto -std=c++20"
cc() { name=$1; shift; echo "== $name"; $G "sources/cpp_opt/$name.cpp" -o "build/cpp_opt/$name" "$@"; }
cc binarytrees   -fopenmp
cc fannkuchredux -pthread
cc fasta
cc knucleotide   -fopenmp
cc mandelbrot    -mno-fma -fno-finite-math-only -fopenmp
cc pidigits      -lgmp
cc regexredux    -fopenmp -lpcre2-8
cc revcomp       -pthread
cc spectralnorm  -fopenmp
# nbody: das C++-Original ist schon schneller als die optimierte C-Fassung; nur zusätzlich -flto.
echo "== nbody"
g++ -pipe -O3 -fomit-frame-pointer -march=native -flto -std=c++17 -Wno-ignored-attributes sources/cpp/nbody.cpp -o build/cpp_opt/nbody

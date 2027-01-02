#!/bin/sh
# Baut die C++-Programme aus cpp/ (Flags aus cpp/*.notes.txt, -march=native statt -march=ivybridge).
set -e
cd "$(dirname "$0")/../.."
mkdir -p build/cpp
G="g++ -pipe -O3 -fomit-frame-pointer -march=native"
cc() { name=$1; src=$2; shift 2; echo "== $name"; $G "$@" "cpp/$src" -o "build/cpp/$name"; }
cc binarytrees   binarytrees-gpp-7.cpp   -std=gnu++17 -ltbb
cc fannkuchredux fannkuchredux-gpp-6.cpp -std=c++17 -fopenmp -fopenmp
cc fasta         fasta-gpp-9.cpp         -std=c++17 -lpthread
cc knucleotide   knucleotide-gpp-2.cpp   -std=c++17 -lpthread
# Die heruntergeladene Datei beginnt mit Leerzeile und BOM; nur die Kopie wird bereinigt.
echo "== mandelbrot"
sed '1{/^$/d}' cpp/mandelbrot-gpp-4.cpp | sed '1s/^\xEF\xBB\xBF//' > build/cpp/mandelbrot.cpp
$G -std=c++17 -mno-fma build/cpp/mandelbrot.cpp -o build/cpp/mandelbrot -pthread
cc nbody         nbody-gpp-0.cpp         -std=c++17 -Wno-ignored-attributes
cc pidigits      pidigits-gpp-4.cpp       -std=c++14 -g -lgmp -lgmpxx
cc regexredux    regexredux-gpp-6.cpp     -std=c++17 -lpcre2-8 -lpthread
cc revcomp       revcomp-gpp-2.cpp        -DSIMD -std=c++11
cc spectralnorm  spectralnorm-gpp-6.cpp   -fopenmp

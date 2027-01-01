#!/bin/sh
# GCC-Backend fuer den Quellcode-vs-Compiler-Vergleich der Goose-Optimierung.
exec gcc "$@" -O3 -march=native -flto

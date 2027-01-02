#!/bin/sh
# C-Backend fuer die optimierte Goose-Variante: Clang mit -O3 -march=native.
exec clang "$@" -O3 -march=native

#!/bin/sh
# Baut die Go-Programme aus sources/go/.
# GOAMD64=v3 entspricht der nativen CPU (Zen 3: AVX2); die notes nannten v2.
set -e
cd "$(dirname "$0")/../.."
mkdir -p build/go
export GOAMD64=${GOAMD64:-v3} GOTOOLCHAIN=local CGO_ENABLED=1
cc() { name=$1; src=$2; echo "== $name"; go build -o "build/go/$name" "sources/go/$src"; }
cc binarytrees   binarytrees.go
cc fannkuchredux fannkuchredux.go
cc fasta         fasta.go
cc knucleotide   knucleotide.go
cc mandelbrot    mandelbrot.go
cc nbody         nbody.go
cc pidigits      pidigits.go
cc revcomp       revcomp.go
cc spectralnorm  spectralnorm.go
# regexredux braucht github.com/GRbit/go-pcre; der Quelltext passt nur zur API von v1.0.0.
echo "== regexredux"
TMP=build/go/.regexredux-mod
rm -rf "$TMP"; mkdir -p "$TMP"
cp sources/go/regexredux.go "$TMP/main.go"
(cd "$TMP" && go mod init regexredux >/dev/null 2>&1 && go get github.com/GRbit/go-pcre@v1.0.0 >/dev/null 2>&1 && go mod tidy >/dev/null 2>&1 && go build -o ../regexredux .)
rm -rf "$TMP"

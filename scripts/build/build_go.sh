#!/bin/sh
# Baut die Go-Programme aus go/.
# GOAMD64=v3 entspricht der nativen CPU (Zen 3: AVX2); die notes nannten v2.
set -e
cd "$(dirname "$0")/../.."
mkdir -p build/go
export GOAMD64=${GOAMD64:-v3} GOTOOLCHAIN=local CGO_ENABLED=1
cc() { name=$1; src=$2; echo "== $name"; go build -o "build/go/$name" "go/$src"; }
cc binarytrees   binarytrees-go-2.go
cc fannkuchredux fannkuchredux-go-3.go
cc fasta         fasta-go-2.go
cc knucleotide   knucleotide-go-7.go
cc mandelbrot    mandelbrot-go-4.go
cc nbody         nbody-go-3.go
cc pidigits      pidigits-go-4.go
cc revcomp       revcomp-go-6.go
cc spectralnorm  spectralnorm-go-4.go
# regexredux braucht github.com/GRbit/go-pcre; der Quelltext passt nur zur API von v1.0.0.
echo "== regexredux"
TMP=build/go/.regexredux-mod
rm -rf "$TMP"; mkdir -p "$TMP"
cp go/regexredux-go-5.go "$TMP/main.go"
(cd "$TMP" && go mod init regexredux >/dev/null 2>&1 && go get github.com/GRbit/go-pcre@v1.0.0 >/dev/null 2>&1 && go mod tidy >/dev/null 2>&1 && go build -o ../regexredux .)
rm -rf "$TMP"

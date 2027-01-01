#!/bin/sh
# Erzeugt Start-Wrapper für die JavaScript-Programme aus javascript/ in build/javascript/.
set -e
cd "$(dirname "$0")/../.."
NODE="${NODE:-node}"
command -v "$NODE" >/dev/null || { echo "FEHLER: node nicht gefunden" >&2; exit 1; }
mkdir -p build/javascript
for b in binarytrees fannkuchredux fasta knucleotide mandelbrot nbody pidigits regexredux revcomp spectralnorm; do
  src=$(ls javascript/$b-*.js | head -1)
  cat > "build/javascript/$b" <<EOF
#!/bin/sh
exec "$(command -v "$NODE")" "$(pwd)/$src" "\$@"
EOF
  chmod +x "build/javascript/$b"
done
echo "JavaScript-Wrapper in build/javascript ($("$NODE" --version))"

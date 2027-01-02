#!/bin/sh
# Erzeugt Start-Wrapper für die optimierten JavaScript-Programme aus sources/javascript_opt/ in build/javascript_opt/.
# NODE_PATH zeigt auf sources/javascript/node_modules (mpzjs für pidigits).
set -e
cd "$(dirname "$0")/../.."
NODE="${NODE:-node}"
command -v "$NODE" >/dev/null || { echo "FEHLER: node nicht gefunden" >&2; exit 1; }
mkdir -p build/javascript_opt
for b in binarytrees fannkuchredux fasta knucleotide mandelbrot nbody pidigits regexredux revcomp spectralnorm; do
  [ -f "sources/javascript_opt/$b.js" ] || { echo "FEHLER: sources/javascript_opt/$b.js fehlt" >&2; exit 1; }
  cat > "build/javascript_opt/$b" <<EOF
#!/bin/sh
export NODE_PATH="$(pwd)/sources/javascript/node_modules"
exec "$(command -v "$NODE")" "$(pwd)/sources/javascript_opt/$b.js" "\$@"
EOF
  chmod +x "build/javascript_opt/$b"
done
echo "JavaScript-opt-Wrapper in build/javascript_opt"

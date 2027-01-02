#!/bin/sh
# Erzeugt Start-Wrapper für die optimierten Python-Programme aus sources/python_opt/ in build/python_opt/.
# Wie build_python.sh: CPython 3.14 mit JIT (PYTHON_JIT=1), -OO und fork-Startmethode.
set -e
cd "$(dirname "$0")/../.."
PYTHON="${PYTHON:-/home/niheb/.local/bin/python3.14}"
if [ ! -x "$PYTHON" ]; then PYTHON=$(command -v python3.14); fi
mkdir -p build/python_opt
for b in binarytrees fannkuchredux fasta knucleotide mandelbrot nbody pidigits regexredux revcomp spectralnorm; do
  [ -f "sources/python_opt/$b.py" ] || { echo "FEHLER: sources/python_opt/$b.py fehlt" >&2; exit 1; }
  cat > "build/python_opt/$b" <<EOF
#!/bin/sh
exec env PYTHON_JIT=1 "$PYTHON" -OO "$(pwd)/sources/support/python/run_fork.py" "$(pwd)/sources/python_opt/$b.py" "\$@"
EOF
  chmod +x "build/python_opt/$b"
done
echo "Python-opt-Wrapper in build/python_opt"

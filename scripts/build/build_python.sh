#!/bin/sh
# Erzeugt Start-Wrapper für die Python-Programme aus sources/python/ in build/python_jit/.
# Verwendet CPython 3.14 (uv-Installation) mit aktiviertem experimentellem JIT.
# sources/support/python/run_fork.py setzt multiprocessing auf "fork" (wie Python 3.13); Python 3.14
# nutzt standardmaessig "forkserver", womit die Benchmarks-Game-Programme nicht laufen.
set -e
cd "$(dirname "$0")/../.."
PYTHON="${PYTHON:-/home/niheb/.local/bin/python3.14}"
if [ ! -x "$PYTHON" ]; then
  PYTHON=$(command -v python3.14)
fi
if ! "$PYTHON" -c 'import sys; raise SystemExit(0 if sys._jit.is_available() else 1)' 2>/dev/null; then
  echo "FEHLER: $PYTHON hat kein JIT (sys._jit.is_available() ist False)" >&2
  exit 1
fi
mkdir -p build/python_jit
for b in binarytrees fannkuchredux fasta knucleotide mandelbrot nbody pidigits regexredux revcomp spectralnorm; do
  src=sources/python/$b.py
  cat > "build/python_jit/$b" <<EOF
#!/bin/sh
exec env PYTHON_JIT=1 "$PYTHON" -OO "$(pwd)/sources/support/python/run_fork.py" "$(pwd)/$src" "\$@"
EOF
  chmod +x "build/python_jit/$b"
done
echo "Python-JIT-Wrapper in build/python_jit ($("$PYTHON" -c 'import sys; print(sys.version.split()[0])'))"

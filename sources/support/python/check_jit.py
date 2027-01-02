#!/usr/bin/env python3
"""Prüft, ob CPython mit aktiviertem JIT gestartet wurde und JIT-Code erzeugt.

Aufruf wie die Python-Wrapper:
  PYTHON_JIT=1 python3.14 -OO sources/support/python/check_jit.py
"""
import sys


def maps_with_exec():
    out = []
    for line in open("/proc/self/maps"):
        parts = line.split()
        if len(parts) >= 2 and "x" in parts[1] and (len(parts) == 5 or "/" not in parts[-1]):
            out.append(line.strip())
    return out


def hot(n):
    s = 0
    for i in range(n):
        s = (s * 3 + i) & 0xFFFF
    return s


def main():
    before = set(maps_with_exec())
    print("python:", sys.version.split()[0])
    print("jit_available:", sys._jit.is_available())
    print("jit_enabled:", sys._jit.is_enabled())
    for _ in range(2000):
        hot(500)
    after = set(maps_with_exec())
    new = sorted(after - before)
    print("jit_active_at_check:", sys._jit.is_active())
    print("new_executable_maps:", len(new))
    for line in new[:5]:
        print(" ", line)
    if not sys._jit.is_enabled():
        raise SystemExit("JIT ist nicht aktiviert (PYTHON_JIT=1 fehlt?)")


if __name__ == "__main__":
    main()

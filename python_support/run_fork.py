# Startet ein Python-Programm so, wie es unter Python 3.13 gemessen wurde:
# multiprocessing verwendet "fork" (Python 3.14 nutzt standardmaessig "forkserver").
import multiprocessing
import os
import sys


def main():
    script = os.path.abspath(sys.argv[1])
    sys.argv = sys.argv[1:]
    sys.path.insert(0, os.path.dirname(script))
    multiprocessing.set_start_method("fork", force=True)
    g = sys.modules["__main__"].__dict__
    g["__file__"] = script
    g["__package__"] = None
    g["__spec__"] = None
    with open(script, "rb") as f:
        code = compile(f.read(), script, "exec")
    exec(code, g)


if __name__ == "__main__":
    main()

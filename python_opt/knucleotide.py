# Optimierte Fassung von knucleotide-python3-3.py
# Zaehlt nur die tatsaechlich benoetigten Muster mit bytes.count und
# leitet ueberlappende Dinukleotid-Zaehlungen aus Mononukleotid- und
# Uebergangszahlen ab. Das Einlesen erfolgt blockweise.

from multiprocessing import Pool, cpu_count
from sys import stdin

TRANSLATION = bytes.maketrans(
    b"GTCAgtca",
    b"\x00\x01\x02\x03\x00\x01\x02\x03")

_MONO = ("G", "A", "T", "C")
_DI = tuple(a + b for a in _MONO for b in _MONO)
_K = ("GGT", "GGTA", "GGTATT", "GGTATTTTAATT", "GGTATTTTAATTTATAGT")

_SEQ = None


def read_three(f, trans):
    CHUNK = 1 << 20
    tail = b""
    while True:
        chunk = f.read(CHUNK)
        if not chunk:
            return bytearray()
        data = tail + chunk
        p = data.find(b">THREE")
        if p != -1:
            nl = data.find(b"\n", p)
            if nl != -1:
                body_rest = data[nl + 1:]
                break
            parts = [data[p:]]
            while True:
                more = f.read(4096)
                if not more:
                    return bytearray()
                idx = more.find(b"\n")
                if idx != -1:
                    body_rest = more[idx + 1:]
                    break
                parts.append(more)
            break
        tail = data[-6:]

    out = bytearray()
    prev = b""
    chunk = body_rest
    while True:
        if chunk:
            data = prev + chunk
            p = data.find(b"\n>")
            if p != -1:
                seg = data[:p]
                out += seg.translate(trans, b"\n\r\t ")
                break
            out += data.translate(trans, b"\n\r\t ")
            prev = data[-1:] if data.endswith(b"\n") else b""
        chunk = f.read(CHUNK)
        if not chunk:
            break
    return out


def count_pattern(pattern):
    return _SEQ.count(pattern)


def main():
    global _SEQ
    seq = read_three(stdin.buffer, TRANSLATION)
    _SEQ = seq

    mono_pat = {c: bytes([TRANSLATION[ord(c)]]) for c in _MONO}
    di_pat = {}
    for a in _MONO:
        for b in _MONO:
            if a != b:
                di_pat[a + b] = bytes([TRANSLATION[ord(a)], TRANSLATION[ord(b)]])
    k_pat = {k: k.encode("ascii").translate(TRANSLATION) for k in _K}

    omit_mono = "C"
    omit_src = "G"
    patterns = []
    keys = []
    for c in _MONO:
        if c == omit_mono:
            continue
        patterns.append(mono_pat[c])
        keys.append(("m", c))
    for key, pat in di_pat.items():
        if key[0] == omit_src:
            continue
        patterns.append(pat)
        keys.append(("d", key))
    for k in _K:
        patterns.append(k_pat[k])
        keys.append(("k", k))

    nworkers = cpu_count() or 1
    tasks = min(nworkers, len(patterns))
    if tasks > 1:
        with Pool(processes=tasks) as pool:
            values = pool.map(count_pattern, patterns)
    else:
        values = [seq.count(p) for p in patterns]

    mono_count = {}
    di_count = {}
    k_count = {}
    for key, val in zip(keys, values):
        t = key[0]
        if t == "m":
            mono_count[key[1]] = val
        elif t == "d":
            di_count[key[1]] = val
        else:
            k_count[key[1]] = val

    n = len(seq)
    mono_count[omit_mono] = n - sum(mono_count[c] for c in _MONO if c != omit_mono)

    first_byte = seq[:1]
    last_byte = seq[-1:]
    for x in _MONO:
        if x == omit_src:
            continue
        out_x = sum(di_count[x + y] for y in _MONO if y != x)
        in_wo = sum(di_count[y + x] for y in _MONO if y != x and y != omit_src)
        first_x = 1 if first_byte == mono_pat[x] else 0
        last_x = 1 if last_byte == mono_pat[x] else 0
        di_count[omit_src + x] = out_x - in_wo - (first_x - last_x)

    for c in _MONO:
        runs = 1 if first_byte == mono_pat[c] else 0
        for other in _MONO:
            if other != c:
                runs += di_count[other + c]
        di_count[c + c] = mono_count[c] - runs
    mono_n = n if n > 0 else 1
    di_n = n - 1 if n - 1 > 0 else 1

    mono_lines = sorted(
        ((c, mono_count[c]) for c in _MONO),
        key=lambda v: (-v[1], v[0]))
    for c, freq in mono_lines:
        print("{0} {1:.3f}".format(c, freq * 100. / mono_n))
    print()

    di_lines = sorted(
        ((k, di_count[k]) for k in _DI),
        key=lambda v: (-v[1], v[0]))
    for k, freq in di_lines:
        print("{0} {1:.3f}".format(k, freq * 100. / di_n))
    print()

    for k in _K:
        print("{1}\t{0}".format(k, k_count[k]))


if __name__ == "__main__":
    main()

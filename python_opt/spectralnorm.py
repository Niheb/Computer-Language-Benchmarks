# Optimierte Fassung von spectralnorm-python3-4.py
# Nenner werden fortlaufend addiert, je acht Zeilen gemeinsam in einer
# Schleife berechnet und zeilenweise ueber alle Kerne parallelisiert.
# Die Summationsreihenfolge jeder Zeile bleibt unveraendert.

from math import sqrt
from multiprocessing import Pool, cpu_count
from sys import argv


def mult_chunk(args):
    vec, start, end, transpose = args
    add = 0 if transpose else 1
    soff = 2 if transpose else 1
    res = [0.0] * (end - start)
    idx = start
    while idx + 8 <= end:
        i0 = idx + 0
        i1 = idx + 1
        i2 = idx + 2
        i3 = idx + 3
        i4 = idx + 4
        i5 = idx + 5
        i6 = idx + 6
        i7 = idx + 7
        d0 = i0 * (i0 + 1) // 2 + add * i0 + 1
        d1 = i1 * (i1 + 1) // 2 + add * i1 + 1
        d2 = i2 * (i2 + 1) // 2 + add * i2 + 1
        d3 = i3 * (i3 + 1) // 2 + add * i3 + 1
        d4 = i4 * (i4 + 1) // 2 + add * i4 + 1
        d5 = i5 * (i5 + 1) // 2 + add * i5 + 1
        d6 = i6 * (i6 + 1) // 2 + add * i6 + 1
        d7 = i7 * (i7 + 1) // 2 + add * i7 + 1
        s0 = i0 + soff
        s1 = i1 + soff
        s2 = i2 + soff
        s3 = i3 + soff
        s4 = i4 + soff
        s5 = i5 + soff
        s6 = i6 + soff
        s7 = i7 + soff
        a0 = 0.0
        a1 = 0.0
        a2 = 0.0
        a3 = 0.0
        a4 = 0.0
        a5 = 0.0
        a6 = 0.0
        a7 = 0.0
        for vj in vec:
            a0 += vj / d0
            a1 += vj / d1
            a2 += vj / d2
            a3 += vj / d3
            a4 += vj / d4
            a5 += vj / d5
            a6 += vj / d6
            a7 += vj / d7
            d0 += s0
            s0 += 1
            d1 += s1
            s1 += 1
            d2 += s2
            s2 += 1
            d3 += s3
            s3 += 1
            d4 += s4
            s4 += 1
            d5 += s5
            s5 += 1
            d6 += s6
            s6 += 1
            d7 += s7
            s7 += 1
        res[i0 - start] = a0
        res[i1 - start] = a1
        res[i2 - start] = a2
        res[i3 - start] = a3
        res[i4 - start] = a4
        res[i5 - start] = a5
        res[i6 - start] = a6
        res[i7 - start] = a7
        idx += 8
    while idx < end:
        i = idx
        d = i * (i + 1) // 2 + add * i + 1
        s = i + soff
        a = 0.0
        for vj in vec:
            a += vj / d
            d += s
            s += 1
        res[i - start] = a
        idx += 1
    return res


def main():
    n = int(argv[1])
    workers = cpu_count() or 1
    if workers > 1:
        nchunks = workers * 2
        step = ((n // nchunks + 7) // 8) * 8
        if step < 8:
            step = 8
        ranges = [(s, min(s + step, n)) for s in range(0, n, step)]
    else:
        ranges = [(0, n)]

    pool = Pool(processes=workers) if workers > 1 else None

    def mult(vec, transpose):
        if pool is None:
            return mult_chunk((vec, 0, n, transpose))
        tasks = [(vec, s, e, transpose) for s, e in ranges]
        out = []
        for part in pool.map(mult_chunk, tasks):
            out.extend(part)
        return out

    u = [1] * n
    v = None
    for _ in range(10):
        tmp = mult(u, False)
        v = mult(tmp, True)
        tmp = mult(v, False)
        u = mult(tmp, True)

    if pool is not None:
        pool.close()
        pool.join()

    vBv = 0
    vv = 0
    for ue, ve in zip(u, v):
        vBv += ue * ve
        vv += ve * ve

    result = sqrt(vBv / vv)
    print("{0:.9f}".format(result))


if __name__ == "__main__":
    main()

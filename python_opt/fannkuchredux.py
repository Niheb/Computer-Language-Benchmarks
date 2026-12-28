# Optimierte Fassung von fannkuchredux-python3-4.py
# Permutationserzeugung und Flip-Zaehlung sind in einer Schleife
# zusammengefasst (keine Generatoren/Kopien pro Permutation), die
# haeufige Rotation i=2 ist als direkter Tausch umgesetzt.

from sys import argv
from math import factorial
from multiprocessing import cpu_count, Pool


def task(n, start, size):
    fact = [1] * (n + 1)
    f = 1
    for i in range(2, n + 1):
        f *= i
        fact[i] = f

    p = bytearray(range(n))
    count = bytearray(n)
    remainder = start
    for v in range(n - 1, 0, -1):
        q, remainder = divmod(remainder, fact[v])
        count[v] = q
        for _ in range(q):
            p[:v], p[v] = p[1:v + 1], p[0]

    swaps = [None] * n
    for i in range(3, n):
        r = list(range(n))
        for v in range(1, i + 1):
            r[:v], r[v] = r[1:v + 1], r[0]
        sw = []
        for dst, src in enumerate(r):
            if dst != src:
                sw.append((dst, src))
        swaps[i] = tuple(sw)

    qbuf = bytearray(n)
    checksum = 0
    maximum = 0
    pairs = size >> 1
    last_pair = pairs - 1

    for pair_index in range(pairs):
        first = p[0]
        if first:
            qbuf[:] = p
            flips = 1
            while True:
                qbuf[:first + 1] = qbuf[first::-1]
                first = qbuf[0]
                if not first:
                    break
                flips += 1
            checksum += flips
            if flips > maximum:
                maximum = flips

        p[0], p[1] = p[1], p[0]
        first = p[0]
        if first:
            qbuf[:] = p
            flips = 1
            while True:
                qbuf[:first + 1] = qbuf[first::-1]
                first = qbuf[0]
                if not first:
                    break
                flips += 1
            checksum -= flips
            if flips > maximum:
                maximum = flips

        if pair_index == last_pair:
            continue

        i = 2
        while count[i] >= i:
            count[i] = 0
            i += 1
        count[i] += 1
        if i == 2:
            p[1], p[2] = p[2], p[1]
        else:
            t = p[:]
            for dst, src in swaps[i]:
                p[dst] = t[src]

    return checksum, maximum


def fannkuch(n):
    if n < 0:
        m = -n
        total = factorial(m)
        p = bytearray(range(m))
        count = bytearray(m)
        print("".join(str(v + 1) for v in p))
        printed = 1
        while printed < total:
            p[0], p[1] = p[1], p[0]
            print("".join(str(v + 1) for v in p))
            printed += 1
            if printed >= total:
                break
            i = 2
            while count[i] >= i:
                count[i] = 0
                i += 1
            count[i] += 1
            r = list(range(m))
            for v in range(1, i + 1):
                r[:v], r[v] = r[1:v + 1], r[0]
            t = p[:]
            for dst, src in enumerate(r):
                p[dst] = t[src]
            print("".join(str(v + 1) for v in p))
            printed += 1
        return

    assert n > 0
    task_count = cpu_count()
    total = factorial(n)
    task_size = (total + task_count - 1) // task_count
    if task_size < 20000:
        task_size = total
        task_count = 1
    assert task_size % 2 == 0

    task_args = [(n, i * task_size, task_size) for i in range(task_count)]
    if task_count > 1:
        with Pool() as pool:
            results = pool.starmap(task, task_args)
    else:
        results = [task(*a) for a in task_args]

    checksum = sum(r[0] for r in results)
    maximum = max(r[1] for r in results)
    print("{0}\nPfannkuchen({1}) = {2}".format(checksum, n, maximum))


if __name__ == "__main__":
    fannkuch(int(argv[1]))

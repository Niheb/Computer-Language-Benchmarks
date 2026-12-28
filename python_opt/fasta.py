# Optimierte Fassung von fasta-python3-5.py
# Die LCG hat modulo 139968 die volle Periode 139968; daher werden die
# Zufallsfolgen einmal pro Periode erzeugt und mit Zeilenumbruechen
# (Breite 60) in grossen Bloecken ausgegeben.

from math import gcd
from sys import argv, stdout

PERIOD = 139968
IA = 3877
IC = 29573
WIDTH = 60

ALU = (
    b"GGCCGGGCGCGGTGGCTCACGCCTGTAATCCCAGCACTTTGGGAGGCCGAGGCGGGCGGA"
    b"TCACCTGAGGTCAGGAGTTCGAGACCAGCCTGGCCAACATGGTGAAACCCCGTCTCTACT"
    b"AAAAATACAAAAATTAGCCGGGCGTGGTGGCGCGCGCCTGTAATCCCAGCTACTCGGGAG"
    b"GCTGAGGCAGGAGAATCGCTTGAACCCGGGAGGCGGAGGTTGCAGTGAGCCGAGATCGCG"
    b"CCACTGCACTCCAGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAA"
)


def cumulative(probs):
    acc = probs[0] * float(PERIOD)
    res = [acc]
    for p in probs[1:]:
        acc = acc + p * float(PERIOD)
        res.append(acc)
    return res


def advance(seed, steps):
    steps %= PERIOD
    for _ in range(steps):
        seed = (seed * IA + IC) % PERIOD
    return seed


def make_lookup(probs, chars):
    table = bytearray(PERIOD)
    start = 0
    for idx, t in enumerate(probs):
        end = int(t)
        if end < t:
            end += 1
        if end > PERIOD:
            end = PERIOD
        if end > start:
            table[start:end] = bytes([chars[idx]]) * (end - start)
            start = end
    if start < PERIOD:
        table[start:] = bytes([chars[len(probs)]]) * (PERIOD - start)
    return bytes(table)


def make_states(start_seed):
    states = [0] * PERIOD
    s = start_seed
    for i in range(PERIOD):
        s = (s * IA + IC) % PERIOD
        states[i] = s
    return states


def write_sequence(write, header, period, total):
    write(header)
    L = len(period)
    cycle_len = L * WIDTH // gcd(L, WIDTH)
    cyc = period * (cycle_len // L)
    block = b"\n".join(cyc[i:i + WIDTH]
                         for i in range(0, cycle_len, WIDTH)) + b"\n"
    full, rem = divmod(total, cycle_len)
    max_blocks = max(1, 16_000_000 // len(block))
    while full:
        k = full if full < max_blocks else max_blocks
        write(block * k)
        full -= k
    if rem:
        write(b"\n".join(cyc[i:min(i + WIDTH, rem)]
                           for i in range(0, rem, WIDTH)) + b"\n")


def fasta(n):
    write = stdout.buffer.write

    iub_probs = cumulative([.27, .12, .12, .27] + [.02] * 11)
    iub_chars = b"acgtBDHKMNRSVWY"
    homo_probs = cumulative([
        0.3029549426680, 0.1979883004921,
        0.1975473066391, 0.3015094502008])
    homo_chars = b"acgt"

    seed1 = 42
    states = make_states(seed1)
    iub_lut = make_lookup(iub_probs, iub_chars)
    homo_lut = make_lookup(homo_probs, homo_chars)
    period_two = bytes(iub_lut[s] for s in states)
    off = (3 * n) % PERIOD
    period_three = bytes(homo_lut[s] for s in states[off:] + states[:off])

    write_sequence(write, b">ONE Homo sapiens alu\n", ALU, 2 * n)
    write_sequence(write, b">TWO IUB ambiguity codes\n", period_two, 3 * n)
    write_sequence(write, b">THREE Homo sapiens frequency\n", period_three, 5 * n)
    stdout.buffer.flush()


if __name__ == "__main__":
    fasta(int(argv[1]))

# Optimierte Fassung von mandelbrot-python3-7.py
# Zeilenweise Berechnung in Bloecken mit unrolled innerer Schleife und
# dynamischer Parallelisierung ueber die Zeilen.

from multiprocessing import Pool, cpu_count
from sys import argv, stdout


def compute_chunk(args):
    y0, y1, n = args
    c1 = 2.0 / n
    bits = (128, 64, 32, 16, 8, 4, 2, 1)
    abs_ = abs
    rowbytes = (n + 7) // 8
    mask = 0xff << (8 - n % 8)
    out = bytearray((y1 - y0) * rowbytes)
    pos = 0

    for y in range(y0, y1):
        c0 = -1.5 + 1j * y * c1 - 1j
        row = bytearray(rowbytes)
        bi = 0
        x = 0
        while bi < rowbytes:
            pixel = 0
            c = x * c1 + c0
            for bit in bits:
                z = c
                for _ in range(7):
                    z = z * z + c
                    z = z * z + c
                    z = z * z + c
                    z = z * z + c
                    z = z * z + c
                    z = z * z + c
                    z = z * z + c
                    if abs_(z) >= 2.0:
                        break
                else:
                    pixel += bit
                c += c1
            row[bi] = pixel
            bi += 1
            x += 8
        row[-1] &= mask
        out[pos:pos + rowbytes] = row
        pos += rowbytes
    return bytes(out)


def mandelbrot(n):
    write = stdout.buffer.write
    write(("P4\n{0} {0}\n".format(n)).encode())

    workers = cpu_count() or 1
    if workers > 1:
        target = workers * 32
        chunk_rows = (n + target - 1) // target
        if chunk_rows < 1:
            chunk_rows = 1
        tasks = ((y, min(y + chunk_rows, n), n)
                 for y in range(0, n, chunk_rows))
        with Pool() as pool:
            for data in pool.imap(compute_chunk, tasks):
                write(data)
    else:
        for data in map(compute_chunk,
                        ((y, min(y + 64, n), n)
                         for y in range(0, n, 64))):
            write(data)
    stdout.buffer.flush()


if __name__ == "__main__":
    mandelbrot(int(argv[1]))

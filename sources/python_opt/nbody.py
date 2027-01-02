# Optimierte Fassung von nbody-python3-1.py
# Die fuenf Koerper und zehn Paare sind vollstaendig in lokale
# Skalarvariablen entrollt; die Reihenfolge aller Gleitkommaoperationen
# entspricht exakt dem Original.

import sys

PI = 3.14159265358979323
SOLAR_MASS = 4 * PI * PI
DAYS_PER_YEAR = 365.24

BODIES = {
    "sun": ([0.0, 0.0, 0.0], [0.0, 0.0, 0.0], SOLAR_MASS),

    "jupiter": ([4.84143144246472090e+00,
                 -1.16032004402742839e+00,
                 -1.03622044471123109e-01],
                [1.66007664274403694e-03 * DAYS_PER_YEAR,
                 7.69901118419740425e-03 * DAYS_PER_YEAR,
                 -6.90460016972063023e-05 * DAYS_PER_YEAR],
                9.54791938424326609e-04 * SOLAR_MASS),

    "saturn": ([8.34336671824457987e+00,
                4.12479856412430479e+00,
                -4.03523417114321381e-01],
               [-2.76742510726862411e-03 * DAYS_PER_YEAR,
                4.99852801234917238e-03 * DAYS_PER_YEAR,
                2.30417297573763929e-05 * DAYS_PER_YEAR],
               2.85885980666130812e-04 * SOLAR_MASS),

    "uranus": ([1.28943695621391310e+01,
                -1.51111514016986312e+01,
                -2.23307578892655734e-01],
               [2.96460137564761618e-03 * DAYS_PER_YEAR,
                2.37847173959480950e-03 * DAYS_PER_YEAR,
                -2.96589568540237556e-05 * DAYS_PER_YEAR],
               4.36624404335156298e-05 * SOLAR_MASS),

    "neptune": ([1.53796971148509165e+01,
                 -2.59193146099879641e+01,
                 1.79258772950371181e-01],
                [2.68067772490389322e-03 * DAYS_PER_YEAR,
                 1.62824170038242295e-03 * DAYS_PER_YEAR,
                 -9.51592254519715870e-05 * DAYS_PER_YEAR],
                5.15138902046611451e-05 * SOLAR_MASS) }


SYSTEM = list(BODIES.values())


def advance(dt, n):
    b0, b1, b2, b3, b4 = SYSTEM
    x0, y0, z0 = b0[0]
    vx0, vy0, vz0 = b0[1]
    m0 = b0[2]
    x1, y1, z1 = b1[0]
    vx1, vy1, vz1 = b1[1]
    m1 = b1[2]
    x2, y2, z2 = b2[0]
    vx2, vy2, vz2 = b2[1]
    m2 = b2[2]
    x3, y3, z3 = b3[0]
    vx3, vy3, vz3 = b3[1]
    m3 = b3[2]
    x4, y4, z4 = b4[0]
    vx4, vy4, vz4 = b4[1]
    m4 = b4[2]

    for _ in range(n):
        dx = x0 - x1
        dy = y0 - y1
        dz = z0 - z1
        mag = dt * ((dx * dx + dy * dy + dz * dz) ** (-1.5))
        b1m = m0 * mag
        b2m = m1 * mag
        vx0 -= dx * b2m
        vy0 -= dy * b2m
        vz0 -= dz * b2m
        vx1 += dx * b1m
        vy1 += dy * b1m
        vz1 += dz * b1m
        dx = x0 - x2
        dy = y0 - y2
        dz = z0 - z2
        mag = dt * ((dx * dx + dy * dy + dz * dz) ** (-1.5))
        b1m = m0 * mag
        b2m = m2 * mag
        vx0 -= dx * b2m
        vy0 -= dy * b2m
        vz0 -= dz * b2m
        vx2 += dx * b1m
        vy2 += dy * b1m
        vz2 += dz * b1m
        dx = x0 - x3
        dy = y0 - y3
        dz = z0 - z3
        mag = dt * ((dx * dx + dy * dy + dz * dz) ** (-1.5))
        b1m = m0 * mag
        b2m = m3 * mag
        vx0 -= dx * b2m
        vy0 -= dy * b2m
        vz0 -= dz * b2m
        vx3 += dx * b1m
        vy3 += dy * b1m
        vz3 += dz * b1m
        dx = x0 - x4
        dy = y0 - y4
        dz = z0 - z4
        mag = dt * ((dx * dx + dy * dy + dz * dz) ** (-1.5))
        b1m = m0 * mag
        b2m = m4 * mag
        vx0 -= dx * b2m
        vy0 -= dy * b2m
        vz0 -= dz * b2m
        vx4 += dx * b1m
        vy4 += dy * b1m
        vz4 += dz * b1m
        dx = x1 - x2
        dy = y1 - y2
        dz = z1 - z2
        mag = dt * ((dx * dx + dy * dy + dz * dz) ** (-1.5))
        b1m = m1 * mag
        b2m = m2 * mag
        vx1 -= dx * b2m
        vy1 -= dy * b2m
        vz1 -= dz * b2m
        vx2 += dx * b1m
        vy2 += dy * b1m
        vz2 += dz * b1m
        dx = x1 - x3
        dy = y1 - y3
        dz = z1 - z3
        mag = dt * ((dx * dx + dy * dy + dz * dz) ** (-1.5))
        b1m = m1 * mag
        b2m = m3 * mag
        vx1 -= dx * b2m
        vy1 -= dy * b2m
        vz1 -= dz * b2m
        vx3 += dx * b1m
        vy3 += dy * b1m
        vz3 += dz * b1m
        dx = x1 - x4
        dy = y1 - y4
        dz = z1 - z4
        mag = dt * ((dx * dx + dy * dy + dz * dz) ** (-1.5))
        b1m = m1 * mag
        b2m = m4 * mag
        vx1 -= dx * b2m
        vy1 -= dy * b2m
        vz1 -= dz * b2m
        vx4 += dx * b1m
        vy4 += dy * b1m
        vz4 += dz * b1m
        dx = x2 - x3
        dy = y2 - y3
        dz = z2 - z3
        mag = dt * ((dx * dx + dy * dy + dz * dz) ** (-1.5))
        b1m = m2 * mag
        b2m = m3 * mag
        vx2 -= dx * b2m
        vy2 -= dy * b2m
        vz2 -= dz * b2m
        vx3 += dx * b1m
        vy3 += dy * b1m
        vz3 += dz * b1m
        dx = x2 - x4
        dy = y2 - y4
        dz = z2 - z4
        mag = dt * ((dx * dx + dy * dy + dz * dz) ** (-1.5))
        b1m = m2 * mag
        b2m = m4 * mag
        vx2 -= dx * b2m
        vy2 -= dy * b2m
        vz2 -= dz * b2m
        vx4 += dx * b1m
        vy4 += dy * b1m
        vz4 += dz * b1m
        dx = x3 - x4
        dy = y3 - y4
        dz = z3 - z4
        mag = dt * ((dx * dx + dy * dy + dz * dz) ** (-1.5))
        b1m = m3 * mag
        b2m = m4 * mag
        vx3 -= dx * b2m
        vy3 -= dy * b2m
        vz3 -= dz * b2m
        vx4 += dx * b1m
        vy4 += dy * b1m
        vz4 += dz * b1m
        x0 += dt * vx0
        y0 += dt * vy0
        z0 += dt * vz0
        x1 += dt * vx1
        y1 += dt * vy1
        z1 += dt * vz1
        x2 += dt * vx2
        y2 += dt * vy2
        z2 += dt * vz2
        x3 += dt * vx3
        y3 += dt * vy3
        z3 += dt * vz3
        x4 += dt * vx4
        y4 += dt * vy4
        z4 += dt * vz4

    b0[0][:] = [x0, y0, z0]
    b0[1][:] = [vx0, vy0, vz0]
    b1[0][:] = [x1, y1, z1]
    b1[1][:] = [vx1, vy1, vz1]
    b2[0][:] = [x2, y2, z2]
    b2[1][:] = [vx2, vy2, vz2]
    b3[0][:] = [x3, y3, z3]
    b3[1][:] = [vx3, vy3, vz3]
    b4[0][:] = [x4, y4, z4]
    b4[1][:] = [vx4, vy4, vz4]


def report_energy():
    e = 0.0
    bodies = SYSTEM
    for i in range(len(bodies) - 1):
        r1, v1, m1 = bodies[i]
        x1, y1, z1 = r1
        for j in range(i + 1, len(bodies)):
            r2, v2, m2 = bodies[j]
            dx = x1 - r2[0]
            dy = y1 - r2[1]
            dz = z1 - r2[2]
            e -= (m1 * m2) / ((dx * dx + dy * dy + dz * dz) ** 0.5)
    for r, v, m in bodies:
        vx, vy, vz = v
        e += m * (vx * vx + vy * vy + vz * vz) / 2.
    print("%.9f" % e)


def offset_momentum(ref):
    px = py = pz = 0.0
    for r, v, m in SYSTEM:
        vx, vy, vz = v
        px -= vx * m
        py -= vy * m
        pz -= vz * m
    r, v, m = ref
    v[0] = px / m
    v[1] = py / m
    v[2] = pz / m


def main(n):
    offset_momentum(BODIES["sun"])
    report_energy()
    advance(0.01, n)
    report_energy()


if __name__ == "__main__":
    main(int(sys.argv[1]))

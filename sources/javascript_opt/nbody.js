'use strict';

/* Optimized nbody: fully unrolled 5-body scalar step in registers/local
   variables, preserving the exact arithmetic evaluation order of the original
   so the toFixed(9) output stays byte-identical. */

const PI = Math.PI;
const SOLAR_MASS = 4 * PI * PI;
const DAYS_PER_YEAR = 365.24;

function energy(x, y, z, vx, vy, vz, m) {
    let e = 0;
    for (let i = 0; i < 5; i++) {
        e += 0.5 * m[i] * (vx[i] * vx[i] + vy[i] * vy[i] + vz[i] * vz[i]);
        for (let j = i + 1; j < 5; j++) {
            const dx = x[i] - x[j];
            const dy = y[i] - y[j];
            const dz = z[i] - z[j];
            const distance = Math.sqrt(dx * dx + dy * dy + dz * dz);
            e -= (m[i] * m[j]) / distance;
        }
    }
    return e;
}

function run(n) {
const dt = 0.01;

// Sun (0)
let x0 = 0.0, y0 = 0.0, z0 = 0.0;
let vx0 = 0.0, vy0 = 0.0, vz0 = 0.0;
const m0 = SOLAR_MASS;

// Jupiter (1)
let x1 = 4.84143144246472090e+00;
let y1 = -1.16032004402742839e+00;
let z1 = -1.03622044471123109e-01;
let vx1 = 1.66007664274403694e-03 * DAYS_PER_YEAR;
let vy1 = 7.69901118419740425e-03 * DAYS_PER_YEAR;
let vz1 = -6.90460016972063023e-05 * DAYS_PER_YEAR;
const m1 = 9.54791938424326609e-04 * SOLAR_MASS;

// Saturn (2)
let x2 = 8.34336671824457987e+00;
let y2 = 4.12479856412430479e+00;
let z2 = -4.03523417114321381e-01;
let vx2 = -2.76742510726862411e-03 * DAYS_PER_YEAR;
let vy2 = 4.99852801234917238e-03 * DAYS_PER_YEAR;
let vz2 = 2.30417297573763929e-05 * DAYS_PER_YEAR;
const m2 = 2.85885980666130812e-04 * SOLAR_MASS;

// Uranus (3)
let x3 = 1.28943695621391310e+01;
let y3 = -1.51111514016986312e+01;
let z3 = -2.23307578892655734e-01;
let vx3 = 2.96460137564761618e-03 * DAYS_PER_YEAR;
let vy3 = 2.37847173959480950e-03 * DAYS_PER_YEAR;
let vz3 = -2.96589568540237556e-05 * DAYS_PER_YEAR;
const m3 = 4.36624404335156298e-05 * SOLAR_MASS;

// Neptune (4)
let x4 = 1.53796971148509165e+01;
let y4 = -2.59193146099879641e+01;
let z4 = 1.79258772950371181e-01;
let vx4 = 2.68067772490389322e-03 * DAYS_PER_YEAR;
let vy4 = 1.62824170038242295e-03 * DAYS_PER_YEAR;
let vz4 = -9.51592254519715870e-05 * DAYS_PER_YEAR;
const m4 = 5.15138902046611451e-05 * SOLAR_MASS;



// offset momentum
let px = 0.0, py = 0.0, pz = 0.0;
px += vx0 * m0; py += vy0 * m0; pz += vz0 * m0;
px += vx1 * m1; py += vy1 * m1; pz += vz1 * m1;
px += vx2 * m2; py += vy2 * m2; pz += vz2 * m2;
px += vx3 * m3; py += vy3 * m3; pz += vz3 * m3;
px += vx4 * m4; py += vy4 * m4; pz += vz4 * m4;
vx0 = -px / SOLAR_MASS;
vy0 = -py / SOLAR_MASS;
vz0 = -pz / SOLAR_MASS;

const eBefore = energy(
        [x0, x1, x2, x3, x4],
        [y0, y1, y2, y3, y4],
        [z0, z1, z2, z3, z4],
        [vx0, vx1, vx2, vx3, vx4],
        [vy0, vy1, vy2, vy3, vy4],
        [vz0, vz1, vz2, vz3, vz4],
        [m0, m1, m2, m3, m4]
    );

for (let step = 0; step < n; step++) {
    // (0, 1)
    {
        const dx = x0 - x1, dy = y0 - y1, dz = z0 - z1;
        const d2 = dx * dx + dy * dy + dz * dz;
        const mag = dt / (d2 * Math.sqrt(d2));
        vx0 -= dx * m1 * mag; vy0 -= dy * m1 * mag; vz0 -= dz * m1 * mag;
        vx1 += dx * m0 * mag; vy1 += dy * m0 * mag; vz1 += dz * m0 * mag;
    }
    // (0, 2)
    {
        const dx = x0 - x2, dy = y0 - y2, dz = z0 - z2;
        const d2 = dx * dx + dy * dy + dz * dz;
        const mag = dt / (d2 * Math.sqrt(d2));
        vx0 -= dx * m2 * mag; vy0 -= dy * m2 * mag; vz0 -= dz * m2 * mag;
        vx2 += dx * m0 * mag; vy2 += dy * m0 * mag; vz2 += dz * m0 * mag;
    }
    // (0, 3)
    {
        const dx = x0 - x3, dy = y0 - y3, dz = z0 - z3;
        const d2 = dx * dx + dy * dy + dz * dz;
        const mag = dt / (d2 * Math.sqrt(d2));
        vx0 -= dx * m3 * mag; vy0 -= dy * m3 * mag; vz0 -= dz * m3 * mag;
        vx3 += dx * m0 * mag; vy3 += dy * m0 * mag; vz3 += dz * m0 * mag;
    }
    // (0, 4)
    {
        const dx = x0 - x4, dy = y0 - y4, dz = z0 - z4;
        const d2 = dx * dx + dy * dy + dz * dz;
        const mag = dt / (d2 * Math.sqrt(d2));
        vx0 -= dx * m4 * mag; vy0 -= dy * m4 * mag; vz0 -= dz * m4 * mag;
        vx4 += dx * m0 * mag; vy4 += dy * m0 * mag; vz4 += dz * m0 * mag;
    }
    // (1, 2)
    {
        const dx = x1 - x2, dy = y1 - y2, dz = z1 - z2;
        const d2 = dx * dx + dy * dy + dz * dz;
        const mag = dt / (d2 * Math.sqrt(d2));
        vx1 -= dx * m2 * mag; vy1 -= dy * m2 * mag; vz1 -= dz * m2 * mag;
        vx2 += dx * m1 * mag; vy2 += dy * m1 * mag; vz2 += dz * m1 * mag;
    }
    // (1, 3)
    {
        const dx = x1 - x3, dy = y1 - y3, dz = z1 - z3;
        const d2 = dx * dx + dy * dy + dz * dz;
        const mag = dt / (d2 * Math.sqrt(d2));
        vx1 -= dx * m3 * mag; vy1 -= dy * m3 * mag; vz1 -= dz * m3 * mag;
        vx3 += dx * m1 * mag; vy3 += dy * m1 * mag; vz3 += dz * m1 * mag;
    }
    // (1, 4)
    {
        const dx = x1 - x4, dy = y1 - y4, dz = z1 - z4;
        const d2 = dx * dx + dy * dy + dz * dz;
        const mag = dt / (d2 * Math.sqrt(d2));
        vx1 -= dx * m4 * mag; vy1 -= dy * m4 * mag; vz1 -= dz * m4 * mag;
        vx4 += dx * m1 * mag; vy4 += dy * m1 * mag; vz4 += dz * m1 * mag;
    }
    // (2, 3)
    {
        const dx = x2 - x3, dy = y2 - y3, dz = z2 - z3;
        const d2 = dx * dx + dy * dy + dz * dz;
        const mag = dt / (d2 * Math.sqrt(d2));
        vx2 -= dx * m3 * mag; vy2 -= dy * m3 * mag; vz2 -= dz * m3 * mag;
        vx3 += dx * m2 * mag; vy3 += dy * m2 * mag; vz3 += dz * m2 * mag;
    }
    // (2, 4)
    {
        const dx = x2 - x4, dy = y2 - y4, dz = z2 - z4;
        const d2 = dx * dx + dy * dy + dz * dz;
        const mag = dt / (d2 * Math.sqrt(d2));
        vx2 -= dx * m4 * mag; vy2 -= dy * m4 * mag; vz2 -= dz * m4 * mag;
        vx4 += dx * m2 * mag; vy4 += dy * m2 * mag; vz4 += dz * m2 * mag;
    }
    // (3, 4)
    {
        const dx = x3 - x4, dy = y3 - y4, dz = z3 - z4;
        const d2 = dx * dx + dy * dy + dz * dz;
        const mag = dt / (d2 * Math.sqrt(d2));
        vx3 -= dx * m4 * mag; vy3 -= dy * m4 * mag; vz3 -= dz * m4 * mag;
        vx4 += dx * m3 * mag; vy4 += dy * m3 * mag; vz4 += dz * m3 * mag;
    }

    x0 += dt * vx0; y0 += dt * vy0; z0 += dt * vz0;
    x1 += dt * vx1; y1 += dt * vy1; z1 += dt * vz1;
    x2 += dt * vx2; y2 += dt * vy2; z2 += dt * vz2;
    x3 += dt * vx3; y3 += dt * vy3; z3 += dt * vz3;
    x4 += dt * vx4; y4 += dt * vy4; z4 += dt * vz4;
}

const eAfter = energy(
        [x0, x1, x2, x3, x4],
        [y0, y1, y2, y3, y4],
        [z0, z1, z2, z3, z4],
        [vx0, vx1, vx2, vx3, vx4],
        [vy0, vy1, vy2, vy3, vy4],
        [vz0, vz1, vz2, vz3, vz4],
        [m0, m1, m2, m3, m4]
    );
process.stdout.write(eBefore.toFixed(9) + '\n' + eAfter.toFixed(9) + '\n');
}

run(+process.argv[2] || 1000);

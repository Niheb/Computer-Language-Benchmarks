import std;
import math;
import os;

const N = 5;
const SOLAR_MASS = 4.0 * PI * PI;
const DAYS_PER_YEAR = 365.24;

struct System {
    m: f64[5],
    x: f64[5],
    y: f64[5],
    z: f64[5],
    vx: f64[5],
    vy: f64[5],
    vz: f64[5],
}

fn init_system() -> System {
    var s = System {
        m: [SOLAR_MASS,
            9.54791938424326609e-04 * SOLAR_MASS,
            2.85885980666130812e-04 * SOLAR_MASS,
            4.36624404335156298e-05 * SOLAR_MASS,
            5.15138902046611451e-05 * SOLAR_MASS],
        x: [0.0, 4.84143144246472090e+00, 8.34336671824457987e+00,
            1.28943695621391310e+01, 1.53796971148509165e+01],
        y: [0.0, -1.16032004402742839e+00, 4.12479856412430479e+00,
            -1.51111514016986312e+01, -2.59193146099879641e+01],
        z: [0.0, -1.03622044471123109e-01, -4.03523417114321381e-01,
            -2.23307578892655734e-01, 1.79258772950371181e-01],
        vx: [0.0,
             1.66007664274403694e-03 * DAYS_PER_YEAR,
             -2.76742510726862411e-03 * DAYS_PER_YEAR,
             2.96460137564761618e-03 * DAYS_PER_YEAR,
             2.68067772490389322e-03 * DAYS_PER_YEAR],
        vy: [0.0,
             7.69901118419740425e-03 * DAYS_PER_YEAR,
             4.99852801234917238e-03 * DAYS_PER_YEAR,
             2.37847173959480950e-03 * DAYS_PER_YEAR,
             1.62824170038242295e-03 * DAYS_PER_YEAR],
        vz: [0.0,
             -6.90460016972063023e-05 * DAYS_PER_YEAR,
             2.30417297573763929e-05 * DAYS_PER_YEAR,
             -2.96589568540237556e-05 * DAYS_PER_YEAR,
             -9.51592254519715870e-05 * DAYS_PER_YEAR],
    };
    return s;
}

fn offset_momentum(s: System&) {
    var px = 0.0;
    var py = 0.0;
    var pz = 0.0;
    for i in N {
        px += s.vx[i] * s.m[i];
        py += s.vy[i] * s.m[i];
        pz += s.vz[i] * s.m[i];
    }
    s.vx[0] = -px / SOLAR_MASS;
    s.vy[0] = -py / SOLAR_MASS;
    s.vz[0] = -pz / SOLAR_MASS;
}

fn energy(s: System&) -> f64 {
    var e = 0.0;
    for i in N {
        e += 0.5 * s.m[i] * (s.vx[i] * s.vx[i] + s.vy[i] * s.vy[i] + s.vz[i] * s.vz[i]);
        for j in i + 1..N {
            let dx = s.x[i] - s.x[j];
            let dy = s.y[i] - s.y[j];
            let dz = s.z[i] - s.z[j];
            let d = sqrt(dx * dx + dy * dy + dz * dz);
            e -= (s.m[i] * s.m[j]) / d;
        }
    }
    return e;
}

fn advance(s: System&, dt: f64, n: i64) {
    for step in n {
        for i in 0..N - 1 {
            var vxi = s.vx[i];
            var vyi = s.vy[i];
            var vzi = s.vz[i];
            for j in i + 1..N {
                let dx = s.x[i] - s.x[j];
                let dy = s.y[i] - s.y[j];
                let dz = s.z[i] - s.z[j];
                let d2 = dx * dx + dy * dy + dz * dz;
                let d = sqrt(d2);
                let mag = dt / (d2 * d);
                let mi = s.m[i];
                let mj = s.m[j];
                vxi -= dx * mj * mag;
                vyi -= dy * mj * mag;
                vzi -= dz * mj * mag;
                s.vx[j] += dx * mi * mag;
                s.vy[j] += dy * mi * mag;
                s.vz[j] += dz * mi * mag;
            }
            s.vx[i] = vxi;
            s.vy[i] = vyi;
            s.vz[i] = vzi;
        }
        for i in N {
            s.x[i] += dt * s.vx[i];
            s.y[i] += dt * s.vy[i];
            s.z[i] += dt * s.vz[i];
        }
    }
}

fn main() {
    let a = args();
    var n: i64 = 0;
    if a.len > 1 {
        let v, ok = parse_int(a[1]);
        n = v;
    }
    var s = init_system();
    offset_momentum(s);
    var out: u8[>..] = [];
    format_flt(out, energy(s), 9);
    out.push('\n');
    advance(s, 0.01, n);
    format_flt(out, energy(s), 9);
    out.push('\n');
    write_stdout(out);
}

import std;
import math;
import os;

fn eval_a(i: i64, j: i64) -> f64 {
    let n = i + j;
    return 1.0 / ((n * (n + 1) / 2 + i + 1) as f64);
}

fn eval_a_times_u(n: i64, u: const f64[:], au: f64[:]) {
    for i in n {
        var s = 0.0;
        for j in n {
            s += eval_a(i, j) * u[j];
        }
        au[i] = s;
    }
}

fn eval_at_times_u(n: i64, u: const f64[:], au: f64[:]) {
    for i in n {
        var s = 0.0;
        for j in n {
            s += eval_a(j, i) * u[j];
        }
        au[i] = s;
    }
}

fn eval_ata_times_u(n: i64, u: const f64[:], atau: f64[:], tmp: f64[:]) {
    eval_a_times_u(n, u, tmp);
    eval_at_times_u(n, tmp, atau);
}

fn main() {
    let a = args();
    var n: i64 = 0;
    if a.len > 1 {
        let v, ok = parse_int(a[1]);
        n = v;
    }
    var u: f64[>..] = [];
    var v: f64[>..] = [];
    var tmp: f64[>..] = [];
    u.resize(n, 1.0);
    v.resize(n, 0.0);
    tmp.resize(n, 0.0);
    for round in 10 {
        eval_ata_times_u(n, u, v, tmp);
        eval_ata_times_u(n, v, u, tmp);
    }
    var uv = 0.0;
    var v2 = 0.0;
    for i in n {
        uv += u[i] * v[i];
        v2 += v[i] * v[i];
    }
    var out: u8[>..] = [];
    format_flt(out, sqrt(uv / v2), 9);
    out.push('\n');
    write_stdout(out);
}

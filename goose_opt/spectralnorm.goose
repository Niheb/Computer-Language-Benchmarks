import std;
import math;
import os;

struct Job { start: i64, end: i64, transpose: bool, u: f64[] }
struct Result { start: i64, vals: f64[] }

fn eval_a(i: i64, j: i64) -> f64 {
    let n = i + j;
    return 1.0 / ((n * (n + 1) / 2 + i + 1) as f64);
}

fn compute_rows(start: i64, end: i64, transpose: bool, u: const f64[:]) -> f64[>..] {
    let n = u.len;
    var vals: f64[>..] = [];
    if transpose {
        for i in start..end {
            var s = 0.0;
            for j in n { s += eval_a(j, i) * u[j]; }
            vals.push(s);
        }
    } else {
        for i in start..end {
            var s = 0.0;
            for j in n { s += eval_a(i, j) * u[j]; }
            vals.push(s);
        }
    }
    return vals;
}

thread_fn worker() {
    loop {
        let job = qget<Job>();
        guard job.start >= 0 else { break; }
        qput(Result { start: job.start, vals: compute_rows(job.start, job.end, job.transpose, job.u[..]) });
    }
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
    let nworkers = max(1, hardware_threads());
    var ids: i64[>..] = [];
    for i in nworkers { ids.push(thread_spawn(worker)); }
    var out_buf: u8[>..] = [];
    var round = 0;
    while round < 10 {
        // v = AtA * u
        // tmp = A * u
        for w in nworkers {
            let start = n * w / nworkers;
            let end = n * (w + 1) / nworkers;
            qput(Job { start: start, end: end, transpose: false, u: copy(u) });
        }
        for w in nworkers {
            let r = qget<Result>();
            for k in r.vals.len { tmp[r.start + k] = r.vals[k]; }
        }
        // v = At * tmp
        for w in nworkers {
            let start = n * w / nworkers;
            let end = n * (w + 1) / nworkers;
            qput(Job { start: start, end: end, transpose: true, u: copy(tmp) });
        }
        for w in nworkers {
            let r = qget<Result>();
            for k in r.vals.len { v[r.start + k] = r.vals[k]; }
        }
        // u = AtA * v
        for w in nworkers {
            let start = n * w / nworkers;
            let end = n * (w + 1) / nworkers;
            qput(Job { start: start, end: end, transpose: false, u: copy(v) });
        }
        for w in nworkers {
            let r = qget<Result>();
            for k in r.vals.len { tmp[r.start + k] = r.vals[k]; }
        }
        for w in nworkers {
            let start = n * w / nworkers;
            let end = n * (w + 1) / nworkers;
            qput(Job { start: start, end: end, transpose: true, u: copy(tmp) });
        }
        for w in nworkers {
            let r = qget<Result>();
            for k in r.vals.len { u[r.start + k] = r.vals[k]; }
        }
        round++;
    }
    for i in nworkers { qput(Job { start: -1, end: -1, transpose: false, u: copy(u) }); }
    for id in ids { thread_wait(id); }
    var uv = 0.0;
    var v2 = 0.0;
    for i in n {
        uv += u[i] * v[i];
        v2 += v[i] * v[i];
    }
    format_flt(out_buf, sqrt(uv / v2), 9);
    out_buf.push('\n');
    write_stdout(out_buf);
}

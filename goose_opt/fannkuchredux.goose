import std;
import os;

struct Job { start: i64, end: i64 }
struct Result { checksum: i64, max_flips: i32 }

fn process_chunk(n: i64, start: i64, end: i64, fact: const i64[:]) -> Result {
    var p: i32[16] = [0; 16];
    var pp: i32[16] = [0; 16];
    var count: i32[16] = [0; 16];
    for i in 16 { p[i] = 0; pp[i] = 0; count[i] = 0; }
    for i in n { p[i] = i as i32; }
    var idx = start;
    var i = n - 1;
    while i > 0 {
        let d = idx / fact[i];
        count[i] = d as i32;
        idx = idx % fact[i];
        for k in n { pp[k] = p[k]; }
        var j: i64 = 0;
        while j <= i {
            let k = j + d;
            p[j] = if k <= i { pp[k] } else { pp[k - i - 1] };
            j++;
        }
        i--;
    }
    var check_sum: i64 = 0;
    var max_flips: i32 = 1;
    var sign = start % 2 == 0;
    idx = start;
    loop {
        let first = p[0];
        if first != 0 {
            var flips: i32 = 1;
            if p[first] != 0 {
                for k in n { pp[k] = p[k]; }
                var p0 = first;
                loop {
                    flips++;
                    var a: i32 = 1;
                    var b: i32 = p0 - 1;
                    while a < b {
                        let t = pp[a];
                        pp[a] = pp[b];
                        pp[b] = t;
                        a++;
                        b--;
                    }
                    let t2 = pp[p0];
                    pp[p0] = p0;
                    p0 = t2;
                    if pp[p0] == 0 { break; }
                }
            }
            if flips > max_flips { max_flips = flips; }
            if sign { check_sum += flips; } else { check_sum -= flips; }
        }
        idx++;
        if idx == end { break; }
        var fst = first;
        if sign {
            let t = p[0];
            p[0] = p[1];
            p[1] = fst;
        } else {
            let t = p[1];
            p[1] = p[2];
            p[2] = t;
            var k: i32 = 2;
            loop {
                count[k]++;
                if count[k] <= k { break; }
                count[k] = 0;
                var j: i32 = 0;
                while j <= k {
                    p[j] = p[j + 1];
                    j++;
                }
                p[k + 1] = fst;
                fst = p[0];
                k++;
            }
        }
        sign = !sign;
    }
    return Result { checksum: check_sum, max_flips: max_flips };
}

thread_fn worker(n: i64) {
    var fact: i64[17] = [1; 17];
    for i in 1..17 { fact[i] = fact[i - 1] * i; }
    loop {
        let job = qget<Job>();
        guard job.start >= 0 else { break; }
        qput(process_chunk(n, job.start, job.end, fact[..]));
    }
}

fn main() {
    let a = args();
    var n: i64 = 12;
    if a.len > 1 {
        let v, ok = parse_int(a[1]);
        n = v;
    }
    var fact: i64[17] = [1; 17];
    for i in 1..17 { fact[i] = fact[i - 1] * i; }
    let total = fact[n];
    let nworkers = max(1, hardware_threads());
    let chunk: i64 = if total > 65536 { 65536 } else { 2 };
    var start: i64 = 0;
    while start < total {
        let end = min(start + chunk, total);
        qput(Job { start: start, end: end });
        start = end;
    }
    for i in nworkers { qput(Job { start: -1, end: -1 }); }
    var ids: i64[>..] = [];
    for i in nworkers { ids.push(thread_spawn(worker, n)); }
    var check_sum: i64 = 0;
    var max_flips: i32 = 1;
    var jobs: i64 = 0;
    var st: i64 = 0;
    while st < total {
        let end = min(st + chunk, total);
        jobs++;
        st = end;
    }
    for i in jobs {
        let r = qget<Result>();
        check_sum += r.checksum;
        if r.max_flips > max_flips { max_flips = r.max_flips; }
    }
    for id in ids { thread_wait(id); }
    var out: u8[>..] = [];
    format(out, check_sum, "\nPfannkuchen(", n, ") = ", max_flips, "\n");
    write_stdout(out);
}

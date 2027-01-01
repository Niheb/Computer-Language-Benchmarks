import std;
import os;

struct Job { depth_idx: i32, depth: i32, count: i64 }
struct Result { depth_idx: i32, checksum: i64 }

recursive fn make_tree(depth: i64, left: i32[>..]&, right: i32[>..]&) -> i32 {
    let idx = left.len as i32;
    left.push(-1);
    right.push(-1);
    if depth > 0 {
        let l = make_tree(depth - 1, left, right);
        let r = make_tree(depth - 1, left, right);
        left[idx] = l;
        right[idx] = r;
    }
    return idx;
}

recursive fn tree_checksum(idx: i32, left: const i32[:], right: const i32[:]) -> i64 {
    let l = left[idx];
    if l < 0 { return 1; }
    return tree_checksum(l, left, right) + tree_checksum(right[idx], left, right) + 1;
}

fn sum_trees(depth: i64, count: i64) -> i64 {
    var left: i32[>..] = [];
    var right: i32[>..] = [];
    var total: i64 = 0;
    for it in count {
        let idx = make_tree(depth, left, right);
        total += tree_checksum(idx, left, right);
        left.resize(0, 0);
        right.resize(0, 0);
    }
    return total;
}

thread_fn worker() {
    loop {
        let job = qget<Job>();
        guard job.depth_idx >= 0 else { break; }
        qput(Result { depth_idx: job.depth_idx, checksum: sum_trees(job.depth, job.count) });
    }
}

fn main() {
    let a = args();
    var arg_n: i64 = 4;
    if a.len > 1 {
        let v, ok = parse_int(a[1]);
        arg_n = v;
    }
    let minimum = 4;
    let maximum = if arg_n < 6 { 6 } else { arg_n };
    var out: u8[>..] = [];
    let stretch = sum_trees(maximum + 1, 1);
    format(out, "stretch tree of depth ", maximum + 1, "\t check: ", stretch, "\n");
    let long_check = sum_trees(maximum, 1);

    let nworkers = max(1, min(hardware_threads(), 6));
    var depths: i64 = 0;
    var d = minimum;
    while d <= maximum { depths++; d += 2; }
    var totals: i64[>..] = [];
    totals.resize(depths, 0);
    var jobs: i64 = 0;
    var di: i64 = 0;
    d = minimum;
    while d <= maximum {
        let iterations = 1 << (maximum - d + minimum);
        let nchunks = min(iterations, nworkers * 4);
        let base = iterations / nchunks;
        let extra = iterations % nchunks;
        var c: i64 = 0;
        while c < nchunks {
            let cnt = base + (if c < extra { 1 } else { 0 });
            qput(Job { depth_idx: di as i32, depth: d as i32, count: cnt });
            jobs++;
            c++;
        }
        di++;
        d += 2;
    }
    for i in nworkers { qput(Job { depth_idx: -1, depth: 0, count: 0 }); }
    var ids: i64[>..] = [];
    for i in nworkers { ids.push(thread_spawn(worker)); }
    for i in jobs {
        let r = qget<Result>();
        totals[r.depth_idx] += r.checksum;
    }
    for id in ids { thread_wait(id); }

    di = 0;
    d = minimum;
    while d <= maximum {
        let iterations = 1 << (maximum - d + minimum);
        format(out, iterations, "\t trees of depth ", d, "\t check: ", totals[di], "\n");
        di++;
        d += 2;
    }
    format(out, "long lived tree of depth ", maximum, "\t check: ", long_check, "\n");
    write_stdout(out);
}

import std;
import os;

var left: i32[>..] = [];
var right: i32[>..] = [];

recursive fn make_tree(depth: i64) -> i32 {
    let idx = left.len as i32;
    left.push(-1);
    right.push(-1);
    if depth > 0 {
        let l = make_tree(depth - 1);
        let r = make_tree(depth - 1);
        left[idx] = l;
        right[idx] = r;
    }
    return idx;
}

recursive fn tree_checksum(idx: i32) -> i64 {
    let l = left[idx];
    if l < 0 { return 1; }
    return tree_checksum(l) + tree_checksum(right[idx]) + 1;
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

    let stretch = make_tree(maximum + 1);
    let sc = tree_checksum(stretch);
    format(out, "stretch tree of depth ", maximum + 1, "\t check: ", sc, "\n");
    left.resize(0, 0);
    right.resize(0, 0);

    let long_idx = make_tree(maximum);
    let long_check = tree_checksum(long_idx);
    left.resize(0, 0);
    right.resize(0, 0);

    var depth = minimum;
    while depth <= maximum {
        let iterations: i64 = 1 << (maximum - depth + minimum);
        var total: i64 = 0;
        for it in iterations {
            let idx = make_tree(depth);
            total += tree_checksum(idx);
            left.resize(0, 0);
            right.resize(0, 0);
        }
        format(out, iterations, "\t trees of depth ", depth, "\t check: ", total, "\n");
        depth += 2;
    }
    format(out, "long lived tree of depth ", maximum, "\t check: ", long_check, "\n");
    write_stdout(out);
}

import std;
import os;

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
    var p: i32[16] = [0; 16];
    var pp: i32[16] = [0; 16];
    var count: i32[16] = [0; 16];
    for i in n { p[i] = i as i32; }
    var check_sum: i64 = 0;
    var max_flips: i32 = 1;
    var sign = true;
    var idx: i64 = 0;
    while idx < total {
        let first = p[0];
        if first != 0 {
            var flips: i32 = 1;
            if p[first] != 0 {
                for k in n { pp[k] = p[k]; }
                var p0 = first;
                loop {
                    flips++;
                    var i: i32 = 1;
                    var j: i32 = p0 - 1;
                    while i < j {
                        let t = pp[i];
                        pp[i] = pp[j];
                        pp[j] = t;
                        i++;
                        j--;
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
        if idx == total { break; }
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
    var out: u8[>..] = [];
    format(out, check_sum, "\nPfannkuchen(", n, ") = ", max_flips, "\n");
    write_stdout(out);
}

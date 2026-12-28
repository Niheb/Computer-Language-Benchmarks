import std;
import os;

extern fn pd_init();
extern fn pd_div(which: i32) -> i64;
extern fn pd_produce(k: u64);
extern fn pd_eliminate(u: u64);

fn main() {
    let a = args();
    var n: i64 = 0;
    if a.len > 1 {
        let v, ok = parse_int(a[1]);
        n = v;
    }
    pd_init();
    var out: u8[>..] = [];
    var i: i64 = 0;
    var k: u64 = 1;
    while i < n {
        let u = pd_div(1);
        let v = pd_div(2);
        if u == v {
            out.push(48 + u as u8);
            i++;
            if i % 10 == 0 {
                out.push('\t');
                out.push(':');
                format(out, i);
                out.push('\n');
            }
            if i == n { break; }
            pd_eliminate(u as u64);
        } else {
            pd_produce(k);
            k++;
        }
    }
    if i % 10 != 0 {
        var p: i64 = 0;
        while p < 10 - i % 10 { out.push(' '); p++; }
        out.push('\t');
        out.push(':');
        format(out, i);
        out.push('\n');
    }
    write_stdout(out);
}

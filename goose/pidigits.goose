import std;
import os;

const BASE = 1000000000;

fn trim(a: u64[>..]&) {
    while a.len > 0 && a[a.len - 1] == 0 { a.pop(); }
}

fn mul_small(a: u64[>..]&, m: u64) {
    if m == 0 { a.resize(0, 0); return; }
    var carry: u64 = 0;
    for &limb in a {
        let t = limb * m + carry;
        limb = t % BASE;
        carry = t / BASE;
    }
    while carry > 0 {
        a.push(carry % BASE);
        carry /= BASE;
    }
}

fn copy_big(a: const u64[:]) -> u64[>..] {
    var r: u64[>..] = [];
    for x in a { r.push(x); }
    return r;
}

fn cmp_big(a: const u64[:], b: const u64[:]) -> i32 {
    if a.len < b.len { return -1; }
    if a.len > b.len { return 1; }
    var i = a.len;
    while i > 0 {
        i--;
        if a[i] < b[i] { return -1; }
        if a[i] > b[i] { return 1; }
    }
    return 0;
}

fn add_inplace(a: u64[>..]&, b: const u64[:]) {
    if a.len < b.len { a.resize(b.len, 0); }
    var carry: u64 = 0;
    var i = 0;
    while i < a.len {
        let bv: u64 = if i < b.len { b[i] } else { 0 };
        let t = a[i] + bv + carry;
        if t >= BASE { a[i] = t - BASE; carry = 1; } else { a[i] = t; carry = 0; }
        i++;
    }
    if carry > 0 { a.push(carry); }
}

fn sub_inplace(a: u64[>..]&, b: const u64[:]) {
    var borrow: i64 = 0;
    for i in a.len {
        let bv: i64 = if i < b.len { b[i] as i64 } else { 0 };
        var cur = a[i] as i64 - bv - borrow;
        if cur < 0 { cur += BASE; borrow = 1; } else { borrow = 0; }
        a[i] = cur as u64;
    }
    trim(a);
}

fn add_mul_small(a: u64[>..]&, b: const u64[:], m: u64) {
    var carry: u64 = 0;
    let blen = b.len;
    var i: i64 = 0;
    while i < blen || carry > 0 || i < a.len {
        if i >= a.len { a.push(0); }
        let bv: u64 = if i < blen { b[i] } else { 0 };
        let t = a[i] + bv * m + carry;
        a[i] = t % BASE;
        carry = t / BASE;
        i++;
    }
}

fn sub_mul_small(a: u64[>..]&, b: const u64[:], m: u64) {
    var tmp = copy_big(b);
    mul_small(tmp, m);
    sub_inplace(a, tmp);
}

fn div_digit(num: const u64[:], den: const u64[:]) -> u64 {
    var tmp = copy_big(num);
    var q: u64 = 0;
    while cmp_big(tmp, den) >= 0 {
        sub_inplace(tmp, den);
        q++;
    }
    return q;
}

fn main() {
    let a = args();
    var n: i64 = 0;
    if a.len > 1 {
        let v, ok = parse_int(a[1]);
        n = v;
    }
    var n1: u64[>..] = [4];
    var n2: u64[>..] = [3];
    var d: u64[>..] = [1];
    var out: u8[>..] = [];
    var i: i64 = 0;
    var k: u64 = 1;
    while i < n {
        let u = div_digit(n1, d);
        let v = div_digit(n2, d);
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
            // extract
            var sub = copy_big(d);
            mul_small(sub, u * 10);
            mul_small(n1, 10);
            sub_inplace(n1, sub);
            mul_small(n2, 10);
            sub_inplace(n2, sub);
        } else {
            let k2 = 2 * k;
            // new n1 = n1*(2k-1) + n2*2
            var a = copy_big(n1);
            mul_small(a, k2 - 1);
            var b = copy_big(n2);
            mul_small(b, 2);
            add_inplace(a, b);
            // new n2 = n1*(k-1) + n2*(k+2)
            var c = copy_big(n1);
            mul_small(c, k - 1);
            var e = copy_big(n2);
            mul_small(e, k + 2);
            add_inplace(c, e);
            n1 = copy(a);
            n2 = copy(c);
            mul_small(d, k2 + 1);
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

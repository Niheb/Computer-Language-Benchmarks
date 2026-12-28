import std;
import math;
import os;

fn main() {
    let a = args();
    var arg_w: i64 = 16000;
    if a.len > 1 {
        let v, ok = parse_int(a[1]);
        arg_w = v;
    }
    let w = ((arg_w + 7) / 8) * 8;
    let scale = 2.0 / w as f64;
    var header: u8[>..] = [];
    format(header, "P4\n", w, " ", w, "\n");
    write_stdout(header);
    var buf: u8[>..] = [];
    var rows_in_buf: i64 = 0;
    for y in w {
        let ci = scale * y as f64 - 1.0;
        var x: i64 = 0;
        while x < w {
            var byte_val: u8 = 0;
            for k in 8 {
                let cr = scale * (x + k) as f64 - 1.5;
                var zr = cr;
                var zi = ci;
                var inside = true;
                for it in 50 {
                    let r2 = zr * zr;
                    let i2 = zi * zi;
                    let sum = r2 + i2;
                    if sum > 4.0 {
                        inside = false;
                        break;
                    }
                    let ri = zr * zi;
                    zr = r2 - i2 + cr;
                    zi = ri + ri + ci;
                }
                byte_val = byte_val << 1;
                if inside { byte_val |= 1; }
            }
            buf.push(byte_val);
            x += 8;
        }
        rows_in_buf++;
        if rows_in_buf == 64 {
            write_stdout(buf);
            buf.resize(0, 0);
            rows_in_buf = 0;
        }
    }
    if buf.len > 0 { write_stdout(buf); }
}

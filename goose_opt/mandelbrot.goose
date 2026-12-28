import std;
import math;
import os;

struct Job { idx: i32 }
struct Block { idx: i32, data: u8[] }

fn render_band(w: i64, band: i64, band_rows: i64) -> u8[>..] {
    let scale = 2.0 / w;
    let y0 = band * band_rows;
    let y1 = min(y0 + band_rows, w);
    var buf: u8[>..] = [];
    var y = y0;
    while y < y1 {
        let ci = scale * y - 1.0;
        var x: i64 = 0;
        while x < w {
            var byte_val: u8 = 0;
            for k in 8 {
                let cr = scale * (x + k) - 1.5;
                var inside = true;
                let dx = cr - 0.25;
                let q = dx * dx + ci * ci;
                let in_cardioid = q * (q + dx) <= 0.25 * ci * ci;
                let ex = cr + 1.0;
                let in_bulb = ex * ex + ci * ci <= 0.0625;
                if !in_cardioid && !in_bulb {
                    var zr = cr;
                    var zi = ci;
                    for it in 50 {
                        let r2 = zr * zr;
                        let i2 = zi * zi;
                        if r2 + i2 > 4.0 { inside = false; break; }
                        let ri = zr * zi;
                        zr = r2 - i2 + cr;
                        zi = ri + ri + ci;
                    }
                }
                byte_val = byte_val << 1;
                if inside { byte_val |= 1; }
            }
            buf.push(byte_val);
            x += 8;
        }
        y++;
    }
    return buf;
}

thread_fn worker(w: i64, band_rows: i64) {
    loop {
        let job = qget<Job>();
        guard job.idx >= 0 else { break; }
        qput(Block { idx: job.idx, data: render_band(w, job.idx, band_rows) });
    }
}

fn main() {
    let a = args();
    var arg_w: i64 = 16000;
    if a.len > 1 {
        let v, ok = parse_int(a[1]);
        arg_w = v;
    }
    let w = ((arg_w + 7) / 8) * 8;
    let band_rows: i64 = 64;
    let nblocks = (w + band_rows - 1) / band_rows;
    let nworkers = max(1, min(hardware_threads(), nblocks));
    var header: u8[>..] = [];
    format(header, "P4\n", w, " ", w, "\n");
    write_stdout(header);
    for b in nblocks { qput(Job { idx: b as i32 }); }
    for i in nworkers { qput(Job { idx: -1 }); }
    var ids: i64[>..] = [];
    for i in nworkers { ids.push(thread_spawn(worker, w, band_rows)); }
    var all: u8[>..] = [];
    var offs: i64[>..] = [];
    offs.resize(nblocks, 0);
    for i in nblocks {
        let blk = qget<Block>();
        offs[blk.idx] = all.len;
        all.append(blk.data);
    }
    for id in ids { thread_wait(id); }
    for b in nblocks {
        let y0 = b * band_rows;
        let rows = min(band_rows, w - y0);
        let length = rows * (w / 8);
        let start = offs[b];
        write_stdout(all[start..start + length]);
    }
}

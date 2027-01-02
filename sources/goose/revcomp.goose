import std;
import os;

fn set_map(tbl: u8[:], a: u8, b: u8) {
    tbl[a as i64] = b;
    tbl[a as i64 + 32] = b;
}

fn init_complement(tbl: u8[:]) {
    for i in 256 { tbl[i] = 0; }
    set_map(tbl, 'A', 'T');
    set_map(tbl, 'C', 'G');
    set_map(tbl, 'G', 'C');
    set_map(tbl, 'T', 'A');
    set_map(tbl, 'U', 'A');
    set_map(tbl, 'M', 'K');
    set_map(tbl, 'R', 'Y');
    set_map(tbl, 'W', 'W');
    set_map(tbl, 'S', 'S');
    set_map(tbl, 'Y', 'R');
    set_map(tbl, 'K', 'M');
    set_map(tbl, 'V', 'B');
    set_map(tbl, 'H', 'D');
    set_map(tbl, 'D', 'H');
    set_map(tbl, 'B', 'V');
    set_map(tbl, 'N', 'N');
}

fn write_sequence(seq: const u8[:], comp: const u8[:]) {
    var out: u8[>..] = [];
    var col: i64 = 0;
    var i = seq.len;
    while i > 0 {
        i--;
        out.push(comp[seq[i] as i64]);
        col++;
        if col == 60 {
            out.push('\n');
            col = 0;
        }
    }
    if col > 0 { out.push('\n'); }
    write_stdout(out);
}

fn main() {
    var comp: u8[256] = [0; 256];
    init_complement(comp[..]);
    var line: u8[>..] = [];
    var seq: u8[>..] = [];
    var out_header: u8[>..] = [];
    while read_line(line) {
        if line.len > 0 && line[0] == '>' {
            if seq.len > 0 {
                write_sequence(seq, comp[..]);
                seq.resize(0, 0);
            }
            out_header.append(line);
            out_header.push('\n');
            write_stdout(out_header);
            out_header.resize(0, 0);
        } else {
            seq.append(line);
        }
        line.resize(0, 0);
    }
    if seq.len > 0 {
        write_sequence(seq, comp[..]);
    }
}

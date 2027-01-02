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

fn main() {
    var input: u8[>..] = [];
    read_stdin(input);
    var comp: u8[256] = [0; 256];
    init_complement(comp[..]);
    let n = input.len;
    var out: u8[>..] = [];
    var i: i64 = 0;
    while i < n {
        if input[i] == '>' {
            while i < n && input[i] != '\n' {
                out.push(input[i]);
                i++;
            }
            if i < n {
                out.push('\n');
                i++;
            }
            let seq_start = i;
            var j = i;
            while j < n {
                if input[j] == '>' && (j == seq_start || input[j - 1] == '\n') { break; }
                j++;
            }
            var col: i64 = 0;
            var k = j;
            while k > seq_start {
                k--;
                let c = input[k];
                if c != '\n' && c != '\r' {
                    out.push(comp[c as i64]);
                    col++;
                    if col == 60 {
                        out.push('\n');
                        col = 0;
                    }
                }
            }
            if col > 0 { out.push('\n'); }
            i = j;
        } else {
            i++;
        }
    }
    write_stdout(out);
}

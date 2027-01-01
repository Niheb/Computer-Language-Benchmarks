import std;
import os;

fn build_table(pats: const i64[:], table: i64[>..]&) {
    table.resize(65536, 0);
    for key in 65536 {
        let d0 = (key >> 14) & 3;
        let d1 = (key >> 12) & 3;
        let d2 = (key >> 10) & 3;
        let d3 = (key >> 8) & 3;
        let d4 = (key >> 6) & 3;
        let d5 = (key >> 4) & 3;
        let d6 = (key >> 2) & 3;
        let d7 = key & 3;
        let m0 = 1 << d0; let m1 = 1 << d1; let m2 = 1 << d2; let m3 = 1 << d3;
        let m4 = 1 << d4; let m5 = 1 << d5; let m6 = 1 << d6; let m7 = 1 << d7;
        var mask = 0;
        for r in 9 {
            var matched = false;
            for a in 2 {
                let o = (r * 2 + a) * 8;
                if (pats[o] & m0) != 0 && (pats[o + 1] & m1) != 0 &&
                   (pats[o + 2] & m2) != 0 && (pats[o + 3] & m3) != 0 &&
                   (pats[o + 4] & m4) != 0 && (pats[o + 5] & m5) != 0 &&
                   (pats[o + 6] & m6) != 0 && (pats[o + 7] & m7) != 0 {
                    matched = true;
                }
            }
            if matched { mask |= 1 << r; }
        }
        table[key] = mask;
    }
}

fn main() {
    var input: u8[>..] = [];
    read_stdin(input);
    let input_len = input.len;
    var seq: u8[>..] = [];
    var in_header = false;
    for c in input {
        if c == '>' { in_header = true; }
        else if c == '\n' { in_header = false; }
        else if !in_header { seq.push(c); }
    }
    let seq_len = seq.len;
    let pats: i64[144] = [1, 4, 4, 4, 8, 1, 1, 1, 8, 8, 8, 1, 2, 2, 2, 8, 14, 4, 4, 4, 8, 1, 1, 1, 8, 8, 8, 1, 2, 2, 2, 7, 1, 11, 4, 4, 8, 1, 1, 1, 8, 8, 8, 1, 2, 2, 13, 8, 1, 4, 11, 4, 8, 1, 1, 1, 8, 8, 8, 1, 2, 13, 2, 8, 1, 4, 4, 11, 8, 1, 1, 1, 8, 8, 8, 1, 13, 2, 2, 8, 1, 4, 4, 4, 7, 1, 1, 1, 8, 8, 8, 14, 2, 2, 2, 8, 1, 4, 4, 4, 8, 14, 1, 1, 8, 8, 7, 1, 2, 2, 2, 8, 1, 4, 4, 4, 8, 1, 14, 1, 8, 7, 8, 1, 2, 2, 2, 8, 1, 4, 4, 4, 8, 1, 1, 14, 7, 8, 8, 1, 2, 2, 2, 8];
    var table: i64[>..] = [];
    build_table(pats[..], table);
    var code_lut: i64[256] = [-1; 256];
    code_lut['A'] = 0; code_lut['a'] = 0;
    code_lut['C'] = 1; code_lut['c'] = 1;
    code_lut['G'] = 2; code_lut['g'] = 2;
    code_lut['T'] = 3; code_lut['t'] = 3;
    var counts: i64[9] = [0; 9];
    var block_until: i64[9] = [0; 9];
    var key: i64 = 0;
    var run: i64 = 0;
    var i: i64 = 0;
    while i < seq_len {
        let code = code_lut[seq[i] as i64];
        if code < 0 {
            key = 0;
            run = 0;
        } else {
            key = ((key << 2) | code) & 65535;
            run++;
            if run >= 8 {
                let mask = table[key];
                if mask != 0 {
                    for r in 9 {
                        let bit = 1 << r;
                        if (mask & bit) != 0 && i >= block_until[r] {
                            counts[r]++;
                            block_until[r] = i + 8;
                        }
                    }
                }
            }
        }
        i++;
    }
    // Sentinel bytes for safe lookahead in replacement length calculation
    for k in 16 { seq.push(0); }
    var tprime_len: i64 = 0;
    var reduction: i64 = 0;
    var open: i64 = 0;
    var gap: i64 = 0;
    i = 0;
    let n = seq_len;
    while i < n {
        let b0 = seq[i];
        let b1 = seq[i + 1];
        let b2 = seq[i + 2];
        var mlen: i64 = 0;
        if b0 == 116 && seq[i + 1] == 72 && seq[i + 2] == 97 && (seq[i + 3] == 78 || seq[i + 3] == 116) {
            mlen = 4;
        } else {
            if (b0 == 97 && b1 == 78 && b2 == 68) ||
               (b0 == 99 && b1 == 97 && b2 == 78) ||
               (b0 == 72 && b1 == 97 && (b2 == 68 || b2 == 83)) ||
               (b0 == 87 && b1 == 97 && b2 == 83) {
                mlen = 3;
            } else if b0 == 97 && (b1 == 78 || b1 == 83) {
                mlen = 2;
            } else if b0 == 97 && b1 == 116 {
                if !(seq[i + 2] == 72 && seq[i + 3] == 97 && (seq[i + 4] == 78 || seq[i + 4] == 116)) {
                    mlen = 2;
                }
            } else if b0 == 66 && b1 == 89 {
                mlen = 2;
            }
        }
        if mlen != 0 {
            tprime_len++;
            if open == 0 { open = 1; gap = 0; }
            else if gap > 0 { reduction += gap + 1; open = 0; gap = 0; }
            i += mlen;
        } else {
            tprime_len++;
            if open != 0 { gap++; }
            i++;
        }
    }
    let end_len = tprime_len - reduction;
    let sources = ["agggtaaa|tttaccct", "[cgt]gggtaaa|tttaccc[acg]", "a[act]ggtaaa|tttacc[agt]t",
                   "ag[act]gtaaa|tttac[agt]ct", "agg[act]taaa|ttta[agt]cct",
                   "aggg[acg]aaa|ttt[cgt]ccct", "agggt[cgt]aa|tt[acg]accct",
                   "agggta[cgt]a|t[acg]taccct", "agggtaa[cgt]|[acg]ttaccct"];
    var out: u8[>..] = [];
    for r in 9 {
        out.append(sources[r]);
        out.push(' ');
        format(out, counts[r]);
        out.push('\n');
    }
    out.push('\n');
    format(out, input_len);
    out.push('\n');
    format(out, seq_len);
    out.push('\n');
    format(out, end_len);
    out.push('\n');
    write_stdout(out);
}

import std;
import os;

fn nucleotide_code(c: u8) -> i64 {
    if c == 'A' || c == 'a' { return 0; }
    if c == 'C' || c == 'c' { return 1; }
    if c == 'G' || c == 'g' { return 2; }
    if c == 'T' || c == 't' { return 3; }
    return -1;
}

fn encode_query(s: const u8[:]) -> u64 {
    var key: u64 = 0;
    for c in s { key = (key << 2) | nucleotide_code(c) as u64; }
    return key;
}

fn nuc_char(code: i64) -> u8 {
    if code == 0 { return 'A'; }
    if code == 1 { return 'C'; }
    if code == 2 { return 'G'; }
    return 'T';
}

fn main() {
    var line: u8[>..] = [];
    var found = false;
    while read_line(line) {
        if starts_with(line, ">THREE") { found = true; break; }
        line.resize(0, 0);
    }
    var c1: i64[4] = [0; 4];
    var c2: i64[16] = [0; 16];
    var counts5: i64[5] = [0; 5];
    let q0 = encode_query("GGT");
    let q1 = encode_query("GGTA");
    let q2 = encode_query("GGTATT");
    let q3 = encode_query("GGTATTTTAATT");
    let q4 = encode_query("GGTATTTTAATTTATAGT");
    let m2: u64 = (1 << 4) - 1;
    let m3: u64 = (1 << 6) - 1;
    let m4: u64 = (1 << 8) - 1;
    let m6: u64 = (1 << 12) - 1;
    let m12: u64 = (1 << 24) - 1;
    let m18: u64 = (1 << 36) - 1;
    var key: u64 = 0;
    var seen: i64 = 0;
    var total: i64 = 0;
    var more = found;
    if more {
        line.resize(0, 0);
        more = read_line(line);
    }
    while more {
        if line.len > 0 && line[0] == '>' { break; }
        for c in line {
            let code = nucleotide_code(c);
            if code >= 0 {
                key = ((key << 2) | code as u64) & m18;
                seen++;
                total++;
                c1[code] += 1;
                if seen >= 2 { c2[(key & m2) as i64] += 1; }
                let k3 = key & m3;
                let k4 = key & m4;
                let k6 = key & m6;
                let k12 = key & m12;
                if seen >= 3 && k3 == q0 { counts5[0]++; }
                if seen >= 4 && k4 == q1 { counts5[1]++; }
                if seen >= 6 && k6 == q2 { counts5[2]++; }
                if seen >= 12 && k12 == q3 { counts5[3]++; }
                if seen >= 18 && key == q4 { counts5[4]++; }
            }
        }
        line.resize(0, 0);
        more = read_line(line);
    }
    var out: u8[>..] = [];
    var idx1: i64[4] = [0, 1, 2, 3];
    var i: i64 = 0;
    while i < 4 {
        var j = i + 1;
        while j < 4 {
            let a = idx1[i];
            let b = idx1[j];
            let swap = if c1[a] < c1[b] { true } else if c1[a] > c1[b] { false } else { a > b };
            if swap { idx1[i] = b; idx1[j] = a; }
            j++;
        }
        i++;
    }
    for q in 4 {
        let k = idx1[q];
        out.push(nuc_char(k));
        out.push(' ');
        let pct: f32 = 100.0 * c1[k] as f32 / total as f32;
        format_flt(out, pct as f64, 3);
        out.push('\n');
    }
    out.push('\n');
    var idx2: i64[16] = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15];
    i = 0;
    while i < 16 {
        var j = i + 1;
        while j < 16 {
            let a = idx2[i];
            let b = idx2[j];
            let swap = if c2[a] < c2[b] { true } else if c2[a] > c2[b] { false } else { a > b };
            if swap { idx2[i] = b; idx2[j] = a; }
            j++;
        }
        i++;
    }
    let denom2 = total - 1;
    for q in 16 {
        let k = idx2[q];
        out.push(nuc_char(k / 4));
        out.push(nuc_char(k % 4));
        out.push(' ');
        let pct: f32 = 100.0 * c2[k] as f32 / denom2 as f32;
        format_flt(out, pct as f64, 3);
        out.push('\n');
    }
    out.push('\n');
    let queries = ["GGT", "GGTA", "GGTATT", "GGTATTTTAATT", "GGTATTTTAATTTATAGT"];
    for q in 5 {
        format(out, counts5[q]);
        out.push('\t');
        out.append(queries[q]);
        out.push('\n');
    }
    write_stdout(out);
}

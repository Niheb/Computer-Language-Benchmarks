import std;
import os;

const IM = 139968;
const IA = 3877;
const IC = 29573;
const LINELEN = 60;
const BUFLINES = 100;

fn repeat_fasta(seq: const u8[:], n: i64) {
    let len = seq.len;
    var buf: u8[>..] = [];
    var pos: i64 = 0;
    var col: i64 = 0;
    var lines: i64 = 0;
    for i in n {
        buf.push(seq[pos]);
        pos++;
        if pos == len { pos = 0; }
        col++;
        if col == LINELEN {
            buf.push('\n');
            col = 0;
            lines++;
            if lines == BUFLINES {
                write_stdout(buf);
                buf.resize(0, 0);
                lines = 0;
            }
        }
    }
    if col > 0 { buf.push('\n'); }
    if buf.len > 0 { write_stdout(buf); }
}

fn build_hash(symb: const u8[:], prob: const f32[:], hash: u8[>..]&) {
    hash.resize(IM, 0);
    var sum: f32 = prob[0];
    var j: i64 = 0;
    for i in IM {
        let r: f32 = (1.0 * i / IM) as f32;
        if r >= sum {
            j++;
            sum += prob[j];
        }
        hash[i] = symb[j];
    }
}

fn random_fasta(symb: const u8[:], prob: const f32[:], n: i64, seed: u32&) {
    var hash: u8[>..] = [];
    build_hash(symb, prob, hash);
    var buf: u8[>..] = [];
    var lines: i64 = 0;
    var col: i64 = 0;
    for i in n {
        seed = (seed * IA + IC) % IM;
        buf.push(hash[seed]);
        col++;
        if col == LINELEN {
            buf.push('\n');
            col = 0;
            lines++;
            if lines == BUFLINES {
                write_stdout(buf);
                buf.resize(0, 0);
                lines = 0;
            }
        }
    }
    if col > 0 { buf.push('\n'); }
    if buf.len > 0 { write_stdout(buf); }
}

fn main() {
    let a = args();
    var n: i64 = 1000;
    if a.len > 1 {
        let v, ok = parse_int(a[1]);
        n = v;
    }
    let alu = "GGCCGGGCGCGGTGGCTCACGCCTGTAATCCCAGCACTTTGGGAGGCCGAGGCGGGCGGATCACCTGAGGTCAGGAGTTCGAGACCAGCCTGGCCAACATGGTGAAACCCCGTCTCTACTAAAAATACAAAAATTAGCCGGGCGTGGTGGCGCGCGCCTGTAATCCCAGCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAACCCGGGAGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTGCACTCCAGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAA";
    let iub = "acgtBDHKMNRSVWY";
    let iub_p: f32[15] = [0.27, 0.12, 0.12, 0.27, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02];
    let homo = "acgt";
    let homo_p: f32[4] = [0.3029549426680, 0.1979883004921, 0.1975473066391, 0.3015094502008];
    var seed: u32 = 42;

    write_stdout(">ONE Homo sapiens alu\n");
    repeat_fasta(alu, n * 2);
    write_stdout(">TWO IUB ambiguity codes\n");
    random_fasta(iub, iub_p, n * 3, seed);
    write_stdout(">THREE Homo sapiens frequency\n");
    random_fasta(homo, homo_p, n * 5, seed);
}

import std;
import os;

const IM = 139968;
const IA = 3877;
const IC = 29573;
const LINELEN = 60;

fn repeat_fasta(seq: const u8[:], n: i64) {
    let len = seq.len;
    let block_chars = 287 * LINELEN;
    var blk: u8[>..] = [];
    var pos: i64 = 0;
    for i in block_chars {
        blk.push(seq[pos]);
        pos++;
        if pos == len { pos = 0; }
        if (i + 1) % LINELEN == 0 { blk.push('\n'); }
    }
    let full = n / block_chars;
    for i in full { write_stdout(blk); }
    let rem = n % block_chars;
    if rem > 0 {
        let lines = rem / LINELEN;
        let partial = rem % LINELEN;
        let bytes = lines * (LINELEN + 1) + partial;
        write_stdout(blk[..bytes]);
        if partial > 0 { write_stdout("\n"); }
    }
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

fn advance_seed(seed: u32, steps: i64) -> u32 {
    var s = seed;
    var k = steps % IM;
    for i in k { s = (s * IA + IC) % IM; }
    return s;
}

fn random_fasta(symb: const u8[:], prob: const f32[:], n: i64, seed: u32) -> u32 {
    var hash: u8[>..] = [];
    build_hash(symb, prob, hash);
    var blk: u8[>..] = [];
    var s = seed;
    let block_chars = 699840;
    for i in block_chars {
        s = (s * IA + IC) % IM;
        blk.push(hash[s]);
        if (i + 1) % LINELEN == 0 { blk.push('\n'); }
    }
    let full = n / block_chars;
    for i in full { write_stdout(blk); }
    let rem = n % block_chars;
    if rem > 0 {
        let lines = rem / LINELEN;
        let partial = rem % LINELEN;
        let bytes = lines * (LINELEN + 1) + partial;
        write_stdout(blk[..bytes]);
        if partial > 0 { write_stdout("\n"); }
    }
    return advance_seed(seed, n);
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
    seed = random_fasta(iub, iub_p, n * 3, seed);
    write_stdout(">THREE Homo sapiens frequency\n");
    seed = random_fasta(homo, homo_p, n * 5, seed);
}

// Optimierte Fassung: Die LCG (mod 139968) hat die volle Periode 139968.
// Die Zufallsfolgen werden einmal pro Periode erzeugt und als Zeilenblöcke
// (Breite 60) wiederholt ausgegeben; die ALU-Folge ebenso als Zyklusblock.
use std::env;
use std::io::{self, Write};

const IM: u64 = 139968;
const IA: u64 = 3877;
const IC: u64 = 29573;
const SEED: u32 = 42;
const LINE_LEN: usize = 60;

const ALU: &[u8] = b"GGCCGGGCGCGGTGGCTCACGCCTGTAATCCCAGCACTTTGG\
GAGGCCGAGGCGGGCGGATCACCTGAGGTCAGGAGTTCGAGA\
CCAGCCTGGCCAACATGGTGAAACCCCGTCTCTACTAAAAAT\
ACAAAAATTAGCCGGGCGTGGTGGCGCGCGCCTGTAATCCCA\
GCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAACCCGGG\
AGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTGCACTCC\
AGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAA";

const IUB_PROB: [f32; 15] = [
    0.27, 0.12, 0.12, 0.27, 0.02, 0.02, 0.02, 0.02,
    0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02,
];
const HOMO_PROB: [f32; 4] = [
    0.3029549426680, 0.1979883004921, 0.1975473066391, 0.3015094502008,
];

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        let t = a % b;
        a = b;
        b = t;
    }
    a
}

fn build_hash(symbols: &[u8], prob: &[f32]) -> Vec<u8> {
    let mut hash = vec![0u8; IM as usize];
    let mut sum = prob[0];
    let mut j = 0usize;
    for i in 0..IM {
        let r = (1.0f64 * i as f64 / IM as f64) as f32;
        if r >= sum {
            j += 1;
            if j < prob.len() {
                sum += prob[j];
            }
        }
        hash[i as usize] = symbols[j];
    }
    hash
}

fn gen_period(hash: &[u8], start_seed: u32) -> Vec<u8> {
    let mut period = vec![0u8; IM as usize];
    let mut s = start_seed as u64;
    for slot in period.iter_mut() {
        s = (s * IA + IC) % IM;
        *slot = hash[s as usize];
    }
    period
}

fn advance_seed(seed: u32, steps: u64) -> u32 {
    let mut s = seed as u64;
    for _ in 0..(steps % IM) {
        s = (s * IA + IC) % IM;
    }
    s as u32
}

fn write_sequence<W: Write>(out: &mut W, period: &[u8], total: u64) -> io::Result<()> {
    let plen = period.len() as u64;
    let clen = plen / gcd(plen, LINE_LEN as u64) * LINE_LEN as u64;
    let lines = clen / LINE_LEN as u64;
    let mut block = Vec::with_capacity((lines * (LINE_LEN as u64 + 1)) as usize);
    for l in 0..lines {
        let base = l * LINE_LEN as u64;
        for j in 0..LINE_LEN {
            block.push(period[((base + j as u64) % plen) as usize]);
        }
        block.push(b'\n');
    }
    let block_len = block.len();
    let full = total / clen;
    for _ in 0..full {
        out.write_all(&block)?;
    }
    let rem = total % clen;
    let full_lines = rem / LINE_LEN as u64;
    let partial = rem % LINE_LEN as u64;
    if full_lines > 0 {
        out.write_all(&block[..(full_lines * (LINE_LEN as u64 + 1)) as usize])?;
    }
    if partial > 0 {
        let off = (full_lines * (LINE_LEN as u64 + 1)) as usize;
        out.write_all(&block[off..off + partial as usize])?;
        out.write_all(b"\n")?;
    }
    let _ = block_len;
    Ok(())
}

fn main() {
    let n: u64 = env::args()
        .nth(1)
        .and_then(|s| s.parse().ok())
        .unwrap_or(1000);
    let stdout = io::stdout();
    let mut out = stdout.lock();

    let period_iub = gen_period(
        &build_hash(b"acgtBDHKMNRSVWY", &IUB_PROB),
        SEED,
    );
    let seed2 = advance_seed(SEED, n * 3);
    let period_homo = gen_period(
        &build_hash(b"acgt", &HOMO_PROB),
        seed2,
    );

    out.write_all(b">ONE Homo sapiens alu\n").unwrap();
    write_sequence(&mut out, ALU, n * 2).unwrap();
    out.write_all(b">TWO IUB ambiguity codes\n").unwrap();
    write_sequence(&mut out, &period_iub, n * 3).unwrap();
    out.write_all(b">THREE Homo sapiens frequency\n").unwrap();
    write_sequence(&mut out, &period_homo, n * 5).unwrap();
}

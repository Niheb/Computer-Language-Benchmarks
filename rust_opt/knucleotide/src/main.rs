// Optimierte Fassung: Ein paralleler Durchlauf über die gemappte Eingabe
// zählt 1-/2-Mer-Häufigkeiten und die fünf Query-Folgen gleichzeitig
// (Prefix-State-Machine); die Eingabe wird nicht kopiert.
use std::env;
use std::io::{self, Read, Write};

const TARGET: [u8; 18] = [2, 2, 3, 0, 3, 3, 3, 3, 0, 0, 3, 3, 3, 0, 3, 0, 2, 3];
const K3_GGT: u32 = 43;
const MAX_PREFIX: usize = 18;

#[derive(Clone, Copy, Default)]
struct Worker {
    c1: [u64; 4],
    c2: [u64; 16],
    q: [u64; 5],
    bases: u64,
}

fn base_table() -> [u8; 256] {
    let mut t = [4u8; 256];
    for &(c, v) in &[(b'A', 0u8), (b'a', 0), (b'C', 1), (b'c', 1),
                     (b'G', 2), (b'g', 2), (b'T', 3), (b't', 3)] {
        t[c as usize] = v;
    }
    t
}

fn load_input() -> (*const u8, usize, bool) {
    unsafe {
        let mut st: libc::stat = std::mem::zeroed();
        if libc::fstat(0, &mut st) == 0
            && st.st_mode & libc::S_IFMT == libc::S_IFREG
            && st.st_size > 0
        {
            let len = st.st_size as usize;
            let p = libc::mmap(std::ptr::null_mut(), len, libc::PROT_READ,
                               libc::MAP_PRIVATE, 0, 0);
            if p != libc::MAP_FAILED {
                return (p as *const u8, len, true);
            }
        }
    }
    let mut buf = Vec::new();
    io::stdin().read_to_end(&mut buf).unwrap();
    let ptr = buf.as_ptr();
    let len = buf.len();
    std::mem::forget(buf);
    (ptr, len, false)
}

fn find_seq_start(data: &[u8]) -> usize {
    let needle = b">THREE";
    let mut pos = 0usize;
    while pos + 6 <= data.len() {
        let p = unsafe {
            libc::memchr(data.as_ptr().add(pos) as *const libc::c_void,
                         b'>' as libc::c_int, data.len() - pos)
        };
        if p.is_null() {
            break;
        }
        let i = p as usize - data.as_ptr() as usize;
        if data.len() - i >= 6 && &data[i..i + 6] == needle {
            if let Some(nl) = data[i..].iter().position(|&b| b == b'\n') {
                return i + nl + 1;
            }
            return data.len();
        }
        pos = i + 1;
    }
    0
}

fn worker_scan(data: &[u8], seq_start: usize, start: usize, stop: usize,
               base: &[u8; 256]) -> Worker {
    let mut w = Worker::default();
    let mut pre = [0u8; MAX_PREFIX];
    let mut npre = 0usize;
    let mut p = start;
    while p > seq_start && npre < MAX_PREFIX {
        p -= 1;
        let c = base[data[p] as usize];
        if c < 4 {
            pre[npre] = c;
            npre += 1;
        }
    }
    let mut progress = 0usize;
    let mut k2 = 0u32;
    let mut k3 = 0u32;
    let mut seen = 0u64;
    for j in (0..npre).rev() {
        let c = pre[j];
        k2 = ((k2 << 2) | c as u32) & 15;
        seen += 1;
        if progress != 0 {
            if c == TARGET[progress] {
                progress += 1;
                if progress == MAX_PREFIX {
                    progress = 0;
                }
            } else {
                progress = 0;
            }
        }
        k3 = ((k3 << 2) | c as u32) & 63;
        if k3 == K3_GGT {
            progress = 3;
        }
    }
    for &b in &data[start..stop] {
        let c = base[b as usize];
        if c >= 4 {
            continue;
        }
        w.bases += 1;
        w.c1[c as usize] += 1;
        k2 = ((k2 << 2) | c as u32) & 15;
        seen += 1;
        if seen >= 2 {
            w.c2[k2 as usize] += 1;
        }
        if progress != 0 {
            if c == TARGET[progress] {
                progress += 1;
                match progress {
                    4 => w.q[1] += 1,
                    6 => w.q[2] += 1,
                    12 => w.q[3] += 1,
                    MAX_PREFIX => {
                        w.q[4] += 1;
                        progress = 0;
                    }
                    _ => {}
                }
            } else {
                progress = 0;
            }
        }
        k3 = ((k3 << 2) | c as u32) & 63;
        if k3 == K3_GGT {
            w.q[0] += 1;
            progress = 3;
        }
    }
    w
}

fn frequencies(counts: &[u64], len: u64, k: usize) -> String {
    let maxkey = if k == 1 { 4 } else { 16 };
    let mut entries: Vec<(u64, u64)> = (0..maxkey)
        .filter(|&key| counts[key] != 0)
        .map(|key| (key as u64, counts[key]))
        .collect();
    entries.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(&b.0)));
    let mut out = String::new();
    for (key, count) in entries {
        let mut key = key;
        let mut name = vec![0u8; k];
        for j in (0..k).rev() {
            name[j] = b"ACGT"[(key & 3) as usize];
            key >>= 2;
        }
        let pct = 100.0f32 * count as f32 / (len - k as u64 + 1) as f32;
        out.push_str(&format!("{} {:.3}\n", String::from_utf8_lossy(&name), pct));
    }
    out
}

fn main() {
    let base = base_table();
    let (ptr, len, mapped) = load_input();
    let data = unsafe { std::slice::from_raw_parts(ptr, len) };
    let seq_start = find_seq_start(data);
    let total = len.saturating_sub(seq_start);
    let mut nthreads = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(1);
    nthreads = nthreads.max(1).min(32);
    if total / 4096 + 1 < nthreads {
        nthreads = total / 4096 + 1;
    }
    let mut acc = Worker::default();
    let workers: Vec<Worker> = std::thread::scope(|scope| {
        let mut handles = Vec::with_capacity(nthreads);
        for tid in 0..nthreads {
            let start = seq_start + total * tid / nthreads;
            let stop = seq_start + total * (tid + 1) / nthreads;
            let base_ref = &base;
            handles.push(scope.spawn(move || {
                worker_scan(data, seq_start, start, stop, base_ref)
            }));
        }
        handles.into_iter().map(|h| h.join().unwrap()).collect()
    });
    for w in workers {
        for i in 0..4 { acc.c1[i] += w.c1[i]; }
        for i in 0..16 { acc.c2[i] += w.c2[i]; }
        for i in 0..5 { acc.q[i] += w.q[i]; }
        acc.bases += w.bases;
    }
    if mapped {
        unsafe { libc::munmap(ptr as *mut libc::c_void, len); }
    } else {
        unsafe { drop(Vec::from_raw_parts(ptr as *mut u8, len, len)); }
    }
    let queries = ["GGT", "GGTA", "GGTATT", "GGTATTTTAATT", "GGTATTTTAATTTATAGT"];
    let out1 = frequencies(&acc.c1, acc.bases, 1);
    let out2 = frequencies(&acc.c2, acc.bases, 2);
    let stdout = io::stdout();
    let mut out = stdout.lock();
    write!(out, "{}\n{}\n", out1, out2).unwrap();
    for i in 0..5 {
        writeln!(out, "{}\t{}", acc.q[i], queries[i]).unwrap();
    }
}

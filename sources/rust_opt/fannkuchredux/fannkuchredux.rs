// Rechenkern aus fannkuchredux.gcc-6 (contributed by Ilya Kurdyukov) nach Rust übertragen.

use rayon::prelude::*;
use std::arch::x86_64::*;

const MAX_N: usize = 16;

struct Tables {
    masks_shift: [[u8; 16]; 16],
    factorials: [u64; MAX_N + 1],
}

fn tables() -> Tables {
    let mut t = Tables { masks_shift: [[0; 16]; 16], factorials: [1; MAX_N + 1] };
    let mut old: [u8; 16] = std::array::from_fn(|j| j as u8);
    for i in 0..MAX_N {
        // Die ersten i + 1 Elemente um eins nach links rotieren, aufbauend auf den vorigen.
        let step: [usize; 16] = std::array::from_fn(|j| if j < i { j + 1 } else if j == i { 0 } else { j });
        old = std::array::from_fn(|j| old[step[j]]);
        t.masks_shift[i] = old;
        t.factorials[i + 1] = t.factorials[i] * (i as u64 + 1);
    }
    t
}

#[inline(always)]
unsafe fn load(a: &[u8; 16]) -> __m128i {
    _mm_loadu_si128(a.as_ptr() as *const __m128i)
}

unsafe fn block(t: &Tables, n: usize, block_start: u64, block_size: u64) -> (i64, u32) {
    let ramp = _mm_setr_epi8(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15);
    let c0 = _mm_setzero_si128();
    let c1 = _mm_set1_epi8(1);
    let mut current = ramp;
    let mut count = c0;

    let mut j = block_start;
    let mut mask = _mm_sub_epi8(ramp, _mm_set1_epi8(n as i8));
    for i in (0..n).rev() {
        let d = j / t.factorials[i];
        j -= d * t.factorials[i];
        let v2 = _mm_set1_epi8(d as i8);
        count = _mm_alignr_epi8::<15>(count, v2);
        let v1 = _mm_add_epi8(ramp, v2);
        let v0 = _mm_add_epi8(mask, v2);
        let v0 = _mm_blendv_epi8(v0, v1, v0);
        let v2 = _mm_shuffle_epi8(current, v0);
        current = _mm_blendv_epi8(current, v2, mask);
        mask = _mm_add_epi8(mask, c1);
    }

    let mut checksum = 0i64;
    let mut max_flips = 0u32;
    let mut left = block_size;
    macro_rules! permutation {
        ($op:tt) => {
            let mut v2 = current;
            let first = _mm_cvtsi128_si32(current);
            let v0 = _mm_sub_epi8(count, ramp);
            let i = _mm_movemask_epi8(v0).trailing_zeros();
            let v0 = _mm_set1_epi8(i as i8);
            let v1 = _mm_andnot_si128(_mm_cmpgt_epi8(v0, ramp), count);
            count = _mm_sub_epi8(v1, _mm_cmpeq_epi8(v0, ramp));
            current = _mm_shuffle_epi8(current, load(&t.masks_shift[(i & 15) as usize]));
            if first & 0xff != 0 {
                let mut flips = 0u32;
                let mut v3 = _mm_shuffle_epi8(v2, c0);
                loop {
                    let v0 = _mm_sub_epi8(v3, ramp);
                    v3 = _mm_shuffle_epi8(v2, v3);
                    let v0 = _mm_blendv_epi8(v0, ramp, v0);
                    v2 = _mm_shuffle_epi8(v2, v0);
                    flips += 1;
                    if _mm_cvtsi128_si32(v3) & 0xff == 0 {
                        break;
                    }
                }
                checksum $op flips as i64;
                max_flips = max_flips.max(flips);
            }
        };
    }
    loop {
        permutation!(+=);
        if left == 1 {
            break;
        }
        permutation!(-=);
        left -= 2;
        if left == 0 {
            break;
        }
    }
    (checksum, max_flips)
}

fn fannkuchredux(n: usize) -> (i64, u32) {
    assert!(n >= 1 && n <= MAX_N);
    let t = tables();
    // n*(n-1) Blöcke der Größe (n-2)!, die ab n = 4 immer gerade ist.
    let blocks = if n >= 4 { (n * (n - 1)) as u64 } else { 1 };
    let size = t.factorials[n] / blocks;
    (0..blocks as usize)
        .into_par_iter()
        .with_max_len(1)
        .map(|b| unsafe { block(&t, n, b as u64 * size, size) })
        .reduce(|| (0, 0), |a, b| (a.0 + b.0, a.1.max(b.1)))
}

fn main() {
    let n = std::env::args().nth(1).and_then(|n| n.parse().ok()).unwrap_or(7);
    let (checksum, max_flips) = fannkuchredux(n);
    println!("{}\nPfannkuchen({}) = {}", checksum, n, max_flips);
}

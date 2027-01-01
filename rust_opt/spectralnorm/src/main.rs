
// The Computer Language Benchmarks Game
// http://benchmarksgame.alioth.debian.org/
//
// contributed by the Rust Project Developers
// contributed by Matt Brubeck
// contributed by TeXitoi
// modified by Tung Duong
// contributed by Cristi Cobzarenco (@cristicbz)
// contributed by Andre Bogus

mod simd {
    use std::arch::x86_64::*;

    use rayon::prelude::*;

    /// Vier Ergebniszeilen je AVX-Register; die Nenner werden fortlaufend addiert.
    fn mult<const TRANSPOSE: bool>(v: &[f64], out: &mut [f64]) {
        out.par_chunks_mut(4).enumerate().for_each(|(chunk, slot)| unsafe {
            let base = 4 * chunk;
            let mut a0 = [0f64; 4];
            let mut s0 = [0f64; 4];
            for k in 0..4 {
                let i = base + k;
                a0[k] = (i * (i + 1) / 2 + if TRANSPOSE { 0 } else { i } + 1) as f64;
                s0[k] = (i + if TRANSPOSE { 2 } else { 1 }) as f64;
            }
            let mut a = _mm256_loadu_pd(a0.as_ptr());
            let mut step = _mm256_loadu_pd(s0.as_ptr());
            let one = _mm256_set1_pd(1.0);
            let mut sum = _mm256_setzero_pd();
            for &x in v {
                sum = _mm256_add_pd(sum, _mm256_div_pd(_mm256_set1_pd(x), a));
                a = _mm256_add_pd(a, step);
                step = _mm256_add_pd(step, one);
            }
            let mut r = [0f64; 4];
            _mm256_storeu_pd(r.as_mut_ptr(), sum);
            slot.copy_from_slice(&r[..slot.len()]);
        });
    }

    fn mult_at_av(v: &[f64], out: &mut [f64], tmp: &mut [f64]) {
        mult::<false>(v, tmp);
        mult::<true>(tmp, out);
    }

    fn dot(v: &[f64], u: &[f64]) -> f64 {
        v.iter().zip(u).map(|(x, y)| x * y).sum()
    }

    pub fn spectralnorm(n: usize) -> f64 {
        let mut u = vec![1.0; n];
        let mut v = vec![0.0; n];
        let mut tmp = vec![0.0; n];

        for _ in 0..10 {
            mult_at_av(&u, &mut v, &mut tmp);
            mult_at_av(&v, &mut u, &mut tmp);
        }

        (dot(&u, &v) / dot(&v, &v)).sqrt()
    }
}

// now here's the actual program
fn main() {
    let n = std::env::args().nth(1)
        .and_then(|n| n.parse().ok())
        .unwrap_or(100);
    let answer = simd::spectralnorm(n);
    println!("{:.9}", answer);
}
    
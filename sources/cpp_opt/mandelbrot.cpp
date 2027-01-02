// Optimierte Fassung von mandelbrot.gcc-6 (contributed by Kevin Miller):
// AVX mit vier statt zwei Werten je Register.
#include <immintrin.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#define STEP(n) \
    zi##n = _mm256_add_pd(_mm256_mul_pd(_mm256_add_pd(zr##n, zr##n), zi##n), ci); \
    zr##n = _mm256_add_pd(_mm256_sub_pd(tr##n, ti##n), cr##n); \
    tr##n = _mm256_mul_pd(zr##n, zr##n); \
    ti##n = _mm256_mul_pd(zi##n, zi##n);

static inline unsigned char mand8(__m256d cr0, __m256d cr1, __m256d ci, unsigned char last) {
    const __m256d four = _mm256_set1_pd(4.0);
    __m256d zr0 = cr0, zr1 = cr1, zi0 = ci, zi1 = ci;
    __m256d tr0 = _mm256_mul_pd(zr0, zr0), tr1 = _mm256_mul_pd(zr1, zr1);
    __m256d ti0 = _mm256_mul_pd(zi0, zi0), ti1 = _mm256_mul_pd(zi1, zi1);
    for (int round = 0; round < 12; round++) {
        for (int k = 0; k < 4; k++) {
            STEP(0)
            STEP(1)
        }
        if (!last) {
            int out0 = _mm256_movemask_pd(_mm256_cmp_pd(_mm256_add_pd(tr0, ti0), four, _CMP_GT_OQ));
            int out1 = _mm256_movemask_pd(_mm256_cmp_pd(_mm256_add_pd(tr1, ti1), four, _CMP_GT_OQ));
            if ((out0 & out1) == 0xf)
                return 0;
        }
    }
    STEP(0)
    STEP(1)
    int in0 = _mm256_movemask_pd(_mm256_cmp_pd(_mm256_add_pd(tr0, ti0), four, _CMP_LE_OQ));
    int in1 = _mm256_movemask_pd(_mm256_cmp_pd(_mm256_add_pd(tr1, ti1), four, _CMP_LE_OQ));
    return (unsigned char)(in0 | (in1 << 4));
}

int main(int argc, char **argv) {
    long size = argc >= 2 ? atoi(argv[1]) : 16000;
    size = (size + 7) & ~7L;
    long row_bytes = size / 8;
    unsigned char *pixels = (unsigned char *)malloc(size * row_bytes);
    if (!pixels) return 1;
    const double inv = 2.0 / size;

    #pragma omp parallel for schedule(dynamic, 1)
    for (long y = 0; y < size; y++) {
        const __m256d ci = _mm256_set1_pd(inv * y - 1.0);
        const __m256d scale = _mm256_set1_pd(inv), off = _mm256_set1_pd(1.5);
        unsigned char last = 0;
        for (long x = 0; x < row_bytes; x++) {
            double b = (double)(x * 8);
            __m256d cr0 = _mm256_sub_pd(_mm256_mul_pd(_mm256_setr_pd(b + 7, b + 6, b + 5, b + 4), scale), off);
            __m256d cr1 = _mm256_sub_pd(_mm256_mul_pd(_mm256_setr_pd(b + 3, b + 2, b + 1, b), scale), off);
            last = mand8(cr0, cr1, ci, last);
            pixels[y * row_bytes + x] = last;
        }
    }

    printf("P4\n%ld %ld\n", size, size);
    fflush(stdout);
    for (long done = 0, total = size * row_bytes; done < total;) {
        ssize_t n = write(STDOUT_FILENO, pixels + done, total - done);
        if (n <= 0) return 1;
        done += n;
    }
    free(pixels);
    return 0;
}

// Optimierte Fassung von spectralnorm.gcc-6 (contributed by Miles):
// vier Ergebniszeilen je AVX-Register, Nenner fortlaufend addiert.
#include <immintrin.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

static void mult(int n, const double *v, double *out, int transpose) {
    #pragma omp for schedule(static)
    for (int c = 0; c < n; c += 4) {
        double a0[4], s0[4], r[4];
        for (int k = 0; k < 4; k++) {
            long i = c + k;
            a0[k] = (double)(i * (i + 1) / 2 + (transpose ? 0 : i) + 1);
            s0[k] = (double)(i + (transpose ? 2 : 1));
        }
        __m256d a = _mm256_loadu_pd(a0), step = _mm256_loadu_pd(s0);
        const __m256d one = _mm256_set1_pd(1.0);
        __m256d sum = _mm256_setzero_pd();
        for (int j = 0; j < n; j++) {
            sum = _mm256_add_pd(sum, _mm256_div_pd(_mm256_set1_pd(v[j]), a));
            a = _mm256_add_pd(a, step);
            step = _mm256_add_pd(step, one);
        }
        _mm256_storeu_pd(r, sum);
        for (int k = 0; k < 4 && c + k < n; k++)
            out[c + k] = r[k];
    }
}

int main(int argc, char *argv[]) {
    int n = argc > 1 ? atoi(argv[1]) : 100;
    double *u = (double *)malloc(n * sizeof(double));
    double *v = (double *)malloc(n * sizeof(double));
    double *tmp = (double *)malloc(n * sizeof(double));
    for (int i = 0; i < n; i++)
        u[i] = 1.0;
    #pragma omp parallel
    for (int i = 0; i < 10; i++) {
        mult(n, u, tmp, 0);
        mult(n, tmp, v, 1);
        mult(n, v, tmp, 0);
        mult(n, tmp, u, 1);
    }
    double uv = 0.0, vv = 0.0;
    for (int i = 0; i < n; i++) {
        uv += u[i] * v[i];
        vv += v[i] * v[i];
    }
    printf("%0.9f\n", sqrt(uv / vv));
    free(u);
    free(v);
    free(tmp);
    return 0;
}

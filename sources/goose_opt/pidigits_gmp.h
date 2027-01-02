#ifndef PIDIGITS_GMP_H
#define PIDIGITS_GMP_H
#include <gmp.h>
static mpz_t pd_n1, pd_n2, pd_d, pd_t1, pd_t2, pd_t3;
static inline void pd_init(void) {
    mpz_inits(pd_n1, pd_n2, pd_d, pd_t1, pd_t2, pd_t3, NULL);
    mpz_set_ui(pd_n1, 4); mpz_set_ui(pd_n2, 3); mpz_set_ui(pd_d, 1);
}
static inline long pd_div(int which) {
    mpz_tdiv_q(pd_t1, which == 1 ? pd_n1 : pd_n2, pd_d);
    return mpz_get_si(pd_t1);
}
static inline void pd_produce(unsigned long k) {
    unsigned long k2 = 2 * k;
    mpz_mul_ui(pd_t2, pd_n2, 2);
    mpz_mul_ui(pd_t1, pd_n1, k2 - 1);
    mpz_add(pd_t1, pd_t1, pd_t2);
    mpz_mul_ui(pd_t2, pd_n2, k + 2);
    mpz_mul_ui(pd_t3, pd_n1, k - 1);
    mpz_add(pd_t2, pd_t2, pd_t3);
    mpz_set(pd_n1, pd_t1);
    mpz_set(pd_n2, pd_t2);
    mpz_mul_ui(pd_d, pd_d, k2 + 1);
}
static inline void pd_eliminate(unsigned long u) {
    mpz_mul_ui(pd_t1, pd_d, u * 10);
    mpz_mul_ui(pd_n1, pd_n1, 10);
    mpz_sub(pd_n1, pd_n1, pd_t1);
    mpz_mul_ui(pd_n2, pd_n2, 10);
    mpz_sub(pd_n2, pd_n2, pd_t1);
}
#endif

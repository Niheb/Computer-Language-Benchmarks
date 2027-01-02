/* Optimierte Fassung von fasta.gcc-3:
 * Die LCG (mod 139968) hat die volle Periode 139968. Daher werden die beiden
 * Zufallsfolgen einmal pro Periode erzeugt und als Zeilenblöcke (Breite 60)
 * wiederholt ausgegeben; die ALU-Folge wird ebenso als Zyklusblock geschrieben.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define IM 139968
#define IA   3877
#define IC  29573
#define SEED   42
#define LINELEN 60

static const char *alu =
  "GGCCGGGCGCGGTGGCTCACGCCTGTAATCCCAGCACTTTGG"
  "GAGGCCGAGGCGGGCGGATCACCTGAGGTCAGGAGTTCGAGA"
  "CCAGCCTGGCCAACATGGTGAAACCCCGTCTCTACTAAAAAT"
  "ACAAAAATTAGCCGGGCGTGGTGGCGCGCGCCTGTAATCCCA"
  "GCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAACCCGGG"
  "AGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTGCACTCC"
  "AGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAA";

static const char *iub = "acgtBDHKMNRSVWY";
static const float iub_p[] = {
  0.27, 0.12, 0.12, 0.27,
  0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02,
  0.02, 0.02, 0.02, 0.02
};

static const char *homosapiens = "acgt";
static const float homosapiens_p[] = {
  0.3029549426680, 0.1979883004921,
  0.1975473066391, 0.3015094502008
};

static void write_all(int fd, const char *buf, size_t len) {
  while (len) {
    ssize_t n = write(fd, buf, len);
    if (n <= 0) exit(1);
    buf += n;
    len -= (size_t)n;
  }
}

static uint64_t gcd_u64(uint64_t a, uint64_t b) {
  while (b) { uint64_t t = a % b; a = b; b = t; }
  return a;
}

static char *build_hash(const char *symb, const float *prob) {
  char *hash = (char *)malloc(IM);
  if (!hash) exit(1);
  float sum = prob[0];
  int j = 0;
  for (int i = 0; i < IM; i++) {
    float r = 1.0f * i / IM;
    if (r >= sum) {
      j++;
      sum += prob[j];
    }
    hash[i] = symb[j];
  }
  return hash;
}

static void gen_period(const char *hash, uint8_t *period, uint32_t start_seed) {
  uint64_t s = start_seed;
  for (int i = 0; i < IM; i++) {
    s = (s * IA + IC) % IM;
    period[i] = (uint8_t)hash[s];
  }
}

static uint32_t advance_seed(uint32_t seed, uint64_t steps) {
  steps %= IM;
  uint64_t s = seed;
  for (uint64_t i = 0; i < steps; i++)
    s = (s * IA + IC) % IM;
  return (uint32_t)s;
}

static inline uint64_t cycle_len(uint64_t plen) {
  return plen / gcd_u64(plen, LINELEN) * LINELEN;
}

static char *make_block(const uint8_t *period, uint64_t plen) {
  uint64_t clen = cycle_len(plen);
  uint64_t lines = clen / LINELEN;
  size_t blen = (size_t)(lines * (LINELEN + 1));
  char *block = (char *)malloc(blen);
  if (!block) exit(1);
  for (uint64_t l = 0; l < lines; l++) {
    char *dst = block + l * (LINELEN + 1);
    uint64_t base = l * LINELEN;
    for (int j = 0; j < LINELEN; j++)
      dst[j] = (char)period[(base + (uint64_t)j) % plen];
    dst[LINELEN] = '\n';
  }
  return block;
}

static void write_sequence(const uint8_t *period, uint64_t plen, uint64_t total) {
  char *block = make_block(period, plen);
  uint64_t clen = cycle_len(plen);
  uint64_t full = total / clen;
  uint64_t rem = total % clen;
  size_t blen = (size_t)((clen / LINELEN) * (LINELEN + 1));
  for (uint64_t i = 0; i < full; i++)
    write_all(1, block, blen);
  uint64_t full_lines = rem / LINELEN;
  uint64_t partial = rem % LINELEN;
  if (full_lines)
    write_all(1, block, (size_t)(full_lines * (LINELEN + 1)));
  if (partial) {
    size_t off = (size_t)(full_lines * (LINELEN + 1));
    write_all(1, block + off, (size_t)partial);
    write_all(1, "\n", 1);
  }
  free(block);
}

static void repeat_fasta(const char *seq, uint64_t n) {
  write_sequence((const uint8_t *)seq, strlen(seq), n);
}

const char header1[] = ">ONE Homo sapiens alu\n";
const char header2[] = ">TWO IUB ambiguity codes\n";
const char header3[] = ">THREE Homo sapiens frequency\n";

int main(int argc, char **argv) {
  uint64_t n = 1000;
  if (argc > 1) n = strtoull(argv[1], NULL, 10);

  write_all(1, header1, sizeof(header1) - 1);
  repeat_fasta(alu, n * 2);

  char *hash_iub = build_hash(iub, iub_p);
  uint8_t period_iub[IM];
  gen_period(hash_iub, period_iub, SEED);
  free(hash_iub);
  uint32_t seed2 = advance_seed(SEED, n * 3);

  write_all(1, header2, sizeof(header2) - 1);
  write_sequence(period_iub, IM, n * 3);

  char *hash_homo = build_hash(homosapiens, homosapiens_p);
  uint8_t period_homo[IM];
  gen_period(hash_homo, period_homo, seed2);
  free(hash_homo);

  write_all(1, header3, sizeof(header3) - 1);
  write_sequence(period_homo, IM, n * 5);
  return 0;
}

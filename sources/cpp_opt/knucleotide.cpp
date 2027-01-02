// Optimierte Fassung von knucleotide.gcc-1:
// Ein paralleler Durchlauf über die gemappte Eingabe zählt 1-/2-Mer-Häufigkeiten
// und die fünf Query-Folgen gleichzeitig (Prefix-State-Machine); die
// Eingabe wird nicht kopiert und nur einmal gelesen.
#include <fcntl.h>
#include <omp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#define OUTPUT_LENGTH 4096
#define MAX_PREFIX 18

static uint8_t base_code[256];

typedef struct {
    uint64_t c1[4], c2[16], q[5], bases;
} worker;

typedef struct {
    uint64_t key, count;
} slot;

static const uint8_t TARGET[MAX_PREFIX] = {
    2, 2, 3, 0, 3, 3, 3, 3, 0, 0, 3, 3, 3, 0, 3, 0, 2, 3
};
#define K3_GGT 43u  /* (2<<2 | 2)<<2 | 3 */

static int compare(const void *a, const void *b) {
    const slot *l = (const slot *)a, *r = (const slot *)b;
    if (l->count != r->count)
        return l->count < r->count ? 1 : -1;
    return l->key > r->key ? 1 : -1;
}

static void frequencies(const uint64_t *counts, size_t len, size_t k, char *out) {
    slot slots[16];
    size_t n = 0;
    size_t maxkey = k == 1 ? 4 : 16;
    for (size_t key = 0; key < maxkey; key++)
        if (counts[key])
            slots[n++] = slot{key, counts[key]};
    qsort(slots, n, sizeof(slot), compare);
    for (size_t pos = 0, i = 0; i < n; i++) {
        char name[32];
        uint64_t key = slots[i].key;
        for (size_t j = k; j-- > 0; key >>= 2)
            name[j] = "ACGT"[key & 3];
        name[k] = 0;
        pos += snprintf(out + pos, OUTPUT_LENGTH - pos, "%s %.3f\n", name,
                        100.0f * slots[i].count / (len - k + 1));
    }
}

static void load_input(const unsigned char **data, size_t *size, int *mapped) {
    struct stat st;
    if (fstat(0, &st) == 0 && S_ISREG(st.st_mode) && st.st_size > 0) {
        void *p = mmap(NULL, (size_t)st.st_size, PROT_READ, MAP_PRIVATE, 0, 0);
        if (p != MAP_FAILED) {
            *data = (const unsigned char *)p;
            *size = (size_t)st.st_size;
            *mapped = 1;
            return;
        }
    }
    size_t cap = 1 << 20, used = 0;
    unsigned char *buf = (unsigned char *)malloc(cap);
    if (!buf) exit(1);
    for (;;) {
        if (used == cap) {
            cap *= 2;
            buf = (unsigned char *)realloc(buf, cap);
            if (!buf) exit(1);
        }
        ssize_t got = read(0, buf + used, cap - used);
        if (got <= 0) break;
        used += (size_t)got;
    }
    *data = buf;
    *size = used;
    *mapped = 0;
}

int main(void) {
    memset(base_code, 4, sizeof(base_code));
    base_code['A'] = base_code['a'] = 0;
    base_code['C'] = base_code['c'] = 1;
    base_code['G'] = base_code['g'] = 2;
    base_code['T'] = base_code['t'] = 3;

    const unsigned char *data;
    size_t size;
    int mapped;
    load_input(&data, &size, &mapped);

    size_t seqStart = 0;
    const unsigned char *end = data + size;
    for (const unsigned char *q = data; q + 6 <= end;) {
        const unsigned char *gt = (const unsigned char *)memchr(q, '>', (size_t)(end - q));
        if (!gt) break;
        if ((size_t)(end - gt) >= 6 && !memcmp(gt, ">THREE", 6)) {
            const unsigned char *nl = (const unsigned char *)memchr(gt, '\n', (size_t)(end - gt));
            seqStart = nl ? (size_t)(nl - data) + 1 : size;
            break;
        }
        q = gt + 1;
    }

    int nthreads = omp_get_max_threads();
    if (nthreads < 1) nthreads = 1;
    if (size > seqStart && (size - seqStart) / 4096 + 1 < (size_t)nthreads)
        nthreads = (int)((size - seqStart) / 4096 + 1);
    if (nthreads < 1) nthreads = 1;

    worker *ws = (worker *)calloc((size_t)nthreads, sizeof(worker));
    if (!ws) exit(1);
    size_t total = size > seqStart ? size - seqStart : 0;

    #pragma omp parallel num_threads(nthreads)
    {
        int tid = omp_get_thread_num();
        worker *w = &ws[tid];
        size_t start = seqStart + total * (size_t)tid / (size_t)nthreads;
        size_t stop = seqStart + total * (size_t)(tid + 1) / (size_t)nthreads;

        uint8_t pre[MAX_PREFIX];
        int npre = 0;
        for (size_t p = start; p > seqStart && npre < MAX_PREFIX;) {
            uint8_t c = base_code[data[--p]];
            if (c < 4) pre[npre++] = c;
        }
        int progress = 0;
        uint32_t k2 = 0, k3 = 0;
        uint64_t seen = 0;
        for (int j = npre - 1; j >= 0; j--) {
            uint8_t c = pre[j];
            k2 = ((k2 << 2) | c) & 15u;
            seen++;
            if (progress != 0) {
                if (c == TARGET[progress]) {
                    progress++;
                    if (progress == MAX_PREFIX) progress = 0;
                } else {
                    progress = 0;
                }
            }
            k3 = ((k3 << 2) | c) & 63u;
            if (k3 == K3_GGT) progress = 3;
        }

        for (size_t idx = start; idx < stop; idx++) {
            uint8_t c = base_code[data[idx]];
            if (c >= 4) continue;
            w->bases++;
            w->c1[c]++;
            k2 = ((k2 << 2) | c) & 15u;
            seen++;
            if (seen >= 2) w->c2[k2]++;
            if (progress != 0) {
                if (c == TARGET[progress]) {
                    progress++;
                    if (progress == 4) w->q[1]++;
                    else if (progress == 6) w->q[2]++;
                    else if (progress == 12) w->q[3]++;
                    else if (progress == MAX_PREFIX) {
                        w->q[4]++;
                        progress = 0;
                    }
                } else {
                    progress = 0;
                }
            }
            k3 = ((k3 << 2) | c) & 63u;
            if (k3 == K3_GGT) {
                w->q[0]++;
                progress = 3;
            }
        }
    }

    uint64_t c1[4] = {0}, c2[16] = {0}, q[5] = {0}, bases = 0;
    for (int t = 0; t < nthreads; t++) {
        for (int i = 0; i < 4; i++) c1[i] += ws[t].c1[i];
        for (int i = 0; i < 16; i++) c2[i] += ws[t].c2[i];
        for (int i = 0; i < 5; i++) q[i] += ws[t].q[i];
        bases += ws[t].bases;
    }
    free(ws);
    if (mapped) munmap((void *)data, size);
    else free((void *)data);

    static char out[7][OUTPUT_LENGTH];
    frequencies(c1, (size_t)bases, 1, out[0]);
    frequencies(c2, (size_t)bases, 2, out[1]);
    static const char *queries[] = {"GGT", "GGTA", "GGTATT", "GGTATTTTAATT", "GGTATTTTAATTTATAGT"};
    for (int i = 0; i < 5; i++)
        snprintf(out[i + 2], OUTPUT_LENGTH, "%ju\t%s", (uintmax_t)q[i], queries[i]);
    for (int i = 0; i < 7; i++)
        printf("%s\n", out[i]);
    return 0;
}

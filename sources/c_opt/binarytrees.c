// Optimierte Fassung von binarytrees.gcc-2 (contributed by Jeremy Zerfas):
// Knoten als uint32-Indizes in einem wiederverwendeten Puffer je Thread statt APR-Pools.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    uint32_t left, right;
} node;

// Die untersten drei Ebenen werden ohne Funktionsaufrufe aufgebaut und geprüft, wie in Rust und Blood.
// Knoten 0 ist die Wurzel, daher bedeutet left == 0 "Blatt".
#define LEVEL static inline __attribute__((always_inline))

LEVEL uint32_t create0(node *nodes, uint32_t *len, int depth) {
    (void)depth;
    uint32_t idx = (*len)++;
    nodes[idx] = (node){0, 0};
    return idx;
}

LEVEL long check0(const node *nodes, uint32_t idx) {
    (void)nodes;
    (void)idx;
    return 1;
}

LEVEL uint32_t create1(node *nodes, uint32_t *len, int depth) {
    uint32_t idx = (*len)++;
    node n = {0, 0};
    if (depth > 0) {
        n.left = create0(nodes, len, depth - 1);
        n.right = create0(nodes, len, depth - 1);
    }
    nodes[idx] = n;
    return idx;
}

LEVEL long check1(const node *nodes, uint32_t idx) {
    node n = nodes[idx];
    if (n.left)
        return check0(nodes, n.left) + check0(nodes, n.right) + 1;
    return 1;
}

LEVEL uint32_t create2(node *nodes, uint32_t *len, int depth) {
    uint32_t idx = (*len)++;
    node n = {0, 0};
    if (depth > 0) {
        n.left = create1(nodes, len, depth - 1);
        n.right = create1(nodes, len, depth - 1);
    }
    nodes[idx] = n;
    return idx;
}

LEVEL long check2(const node *nodes, uint32_t idx) {
    node n = nodes[idx];
    if (n.left)
        return check1(nodes, n.left) + check1(nodes, n.right) + 1;
    return 1;
}

LEVEL uint32_t create3(node *nodes, uint32_t *len, int depth) {
    uint32_t idx = (*len)++;
    node n = {0, 0};
    if (depth > 0) {
        n.left = create2(nodes, len, depth - 1);
        n.right = create2(nodes, len, depth - 1);
    }
    nodes[idx] = n;
    return idx;
}

LEVEL long check3(const node *nodes, uint32_t idx) {
    node n = nodes[idx];
    if (n.left)
        return check2(nodes, n.left) + check2(nodes, n.right) + 1;
    return 1;
}

static uint32_t create_tree(node *nodes, uint32_t *len, int depth) {
    if (depth <= 3)
        return create3(nodes, len, depth);
    uint32_t idx = (*len)++;
    node n;
    n.left = create_tree(nodes, len, depth - 1);
    n.right = create_tree(nodes, len, depth - 1);
    nodes[idx] = n;
    return idx;
}

static long checksum(const node *nodes, uint32_t idx, int depth) {
    if (depth <= 3)
        return check3(nodes, idx);
    node n = nodes[idx];
    return checksum(nodes, n.left, depth - 1) + checksum(nodes, n.right, depth - 1) + 1;
}

static node *alloc_tree(int depth) {
    node *nodes = malloc((((size_t)1 << (depth + 1)) - 1) * sizeof(node));
    if (!nodes) exit(1);
    return nodes;
}

int main(int argc, char *argv[]) {
    const int min_depth = 4;
    const int n = argc > 1 ? atoi(argv[1]) : 10;
    const int max_depth = n < min_depth + 2 ? min_depth + 2 : n;

    node *stretch = alloc_tree(max_depth + 1);
    uint32_t len = 0;
    create_tree(stretch, &len, max_depth + 1);
    printf("stretch tree of depth %d\t check: %ld\n", max_depth + 1, checksum(stretch, 0, max_depth + 1));
    free(stretch);

    node *long_lived = alloc_tree(max_depth);
    len = 0;
    create_tree(long_lived, &len, max_depth);

    for (int depth = min_depth; depth <= max_depth; depth += 2) {
        long iterations = 1L << (max_depth - depth + min_depth);
        long total = 0;
        #pragma omp parallel
        {
            node *nodes = alloc_tree(depth);
            #pragma omp for schedule(dynamic, iterations / 256 + 1) reduction(+ : total)
            for (long i = 0; i < iterations; i++) {
                uint32_t used = 0;
                create_tree(nodes, &used, depth);
                total += checksum(nodes, 0, depth);
            }
            free(nodes);
        }
        printf("%ld\t trees of depth %d\t check: %ld\n", iterations, depth, total);
    }

    printf("long lived tree of depth %d\t check: %ld\n", max_depth, checksum(long_lived, 0, max_depth));
    free(long_lived);
    return 0;
}

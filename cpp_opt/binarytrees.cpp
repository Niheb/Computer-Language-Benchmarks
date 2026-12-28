// Optimierte C++-Fassung, Technik wie c_opt/binarytrees.c:
// Knoten als uint32-Indizes in einem wiederverwendeten Puffer je Thread.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

namespace {

// Knoten 0 ist die Wurzel, daher bedeutet left == 0 "Blatt".
struct Node {
    std::uint32_t left, right;
};

#define ALWAYS_INLINE __attribute__((always_inline)) inline

// Die untersten drei Ebenen werden ohne Funktionsaufrufe aufgebaut und geprüft.
template <int Level>
ALWAYS_INLINE std::uint32_t create_leaves(Node *nodes, std::uint32_t &len, int depth) {
    std::uint32_t idx = len++;
    Node n{0, 0};
    if constexpr (Level > 0) {
        if (depth > 0) {
            n.left = create_leaves<Level - 1>(nodes, len, depth - 1);
            n.right = create_leaves<Level - 1>(nodes, len, depth - 1);
        }
    }
    nodes[idx] = n;
    return idx;
}

template <int Level>
ALWAYS_INLINE long check_leaves(const Node *nodes, std::uint32_t idx) {
    if constexpr (Level > 0) {
        const Node n = nodes[idx];
        if (n.left)
            return check_leaves<Level - 1>(nodes, n.left) + check_leaves<Level - 1>(nodes, n.right) + 1;
    }
    return 1;
}

std::uint32_t create(Node *nodes, std::uint32_t &len, int depth) {
    if (depth <= 3)
        return create_leaves<3>(nodes, len, depth);
    std::uint32_t idx = len++;
    Node n;
    n.left = create(nodes, len, depth - 1);
    n.right = create(nodes, len, depth - 1);
    nodes[idx] = n;
    return idx;
}

long check(const Node *nodes, std::uint32_t idx, int depth) {
    if (depth <= 3)
        return check_leaves<3>(nodes, idx);
    const Node n = nodes[idx];
    return check(nodes, n.left, depth - 1) + check(nodes, n.right, depth - 1) + 1;
}

std::size_t node_count(int depth) { return (std::size_t{1} << (depth + 1)) - 1; }

long build_and_check(std::vector<Node> &nodes, int depth) {
    std::uint32_t len = 0;
    create(nodes.data(), len, depth);
    return check(nodes.data(), 0, depth);
}

} // namespace

int main(int argc, char *argv[]) {
    const int min_depth = 4;
    const int n = argc > 1 ? std::atoi(argv[1]) : 10;
    const int max_depth = n < min_depth + 2 ? min_depth + 2 : n;

    {
        std::vector<Node> stretch(node_count(max_depth + 1));
        std::printf("stretch tree of depth %d\t check: %ld\n", max_depth + 1,
                    build_and_check(stretch, max_depth + 1));
    }

    std::vector<Node> long_lived(node_count(max_depth));
    std::uint32_t len = 0;
    create(long_lived.data(), len, max_depth);

    for (int depth = min_depth; depth <= max_depth; depth += 2) {
        const long iterations = 1L << (max_depth - depth + min_depth);
        long total = 0;
        #pragma omp parallel
        {
            std::vector<Node> nodes(node_count(depth));
            #pragma omp for schedule(dynamic, iterations / 256 + 1) reduction(+ : total)
            for (long i = 0; i < iterations; i++)
                total += build_and_check(nodes, depth);
        }
        std::printf("%ld\t trees of depth %d\t check: %ld\n", iterations, depth, total);
    }

    std::printf("long lived tree of depth %d\t check: %ld\n", max_depth,
                check(long_lived.data(), 0, max_depth));
}

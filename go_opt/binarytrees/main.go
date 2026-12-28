// Optimierte Fassung von binarytrees-go-2: Knoten als uint32-Indizes in einem
// wiederverwendeten Puffer je Goroutine statt einzelner Heap-Objekte.
package main

import (
	"fmt"
	"os"
	"runtime"
	"strconv"
	"sync"
	"sync/atomic"
)

// Knoten 0 ist die Wurzel, daher bedeutet left == 0 "Blatt".
type node struct{ left, right uint32 }

// Die untersten Ebenen werden ohne Rekursion aufgebaut und geprüft.
func create1(nodes []node, n uint32) uint32 {
	s := nodes[n : n+3]
	s[0] = node{n + 1, n + 2}
	s[1] = node{}
	s[2] = node{}
	return n + 3
}

func create2(nodes []node, n uint32) uint32 {
	nodes[n] = node{n + 1, n + 4}
	create1(nodes, n+1)
	return create1(nodes, n+4)
}

func create(nodes []node, n uint32, depth int) uint32 {
	switch depth {
	case 0:
		nodes[n] = node{}
		return n + 1
	case 1:
		return create1(nodes, n)
	case 2:
		return create2(nodes, n)
	}
	left := n + 1
	right := create(nodes, left, depth-1)
	end := create(nodes, right, depth-1)
	nodes[n] = node{left, right}
	return end
}

func check1(nodes []node, i uint32) int {
	if nodes[i].left != 0 {
		return 3
	}
	return 1
}

func check2(nodes []node, i uint32) int {
	n := nodes[i]
	if n.left != 0 {
		return 1 + check1(nodes, n.left) + check1(nodes, n.right)
	}
	return 1
}

func check(nodes []node, i uint32, depth int) int {
	if depth <= 2 {
		return check2(nodes, i)
	}
	n := nodes[i]
	return 1 + check(nodes, n.left, depth-1) + check(nodes, n.right, depth-1)
}

func tree(depth int) []node {
	nodes := make([]node, 1<<(depth+1)-1)
	create(nodes, 0, depth)
	return nodes
}

func main() {
	const minDepth = 4
	n := 10
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	maxDepth := max(n, minDepth+2)

	fmt.Printf("stretch tree of depth %d\t check: %d\n", maxDepth+1, check(tree(maxDepth+1), 0, maxDepth+1))
	longLived := tree(maxDepth)

	workers := runtime.NumCPU()
	for depth := minDepth; depth <= maxDepth; depth += 2 {
		iterations := 1 << (maxDepth - depth + minDepth)
		grain := int64(iterations/256 + 1)
		var next, total atomic.Int64
		var wg sync.WaitGroup
		for range workers {
			wg.Go(func() {
				nodes := make([]node, 1<<(depth+1)-1)
				sum := 0
				for {
					start := next.Add(grain) - grain
					if start >= int64(iterations) {
						break
					}
					for range min(grain, int64(iterations)-start) {
						create(nodes, 0, depth)
						sum += check(nodes, 0, depth)
					}
				}
				total.Add(int64(sum))
			})
		}
		wg.Wait()
		fmt.Printf("%d\t trees of depth %d\t check: %d\n", iterations, depth, total.Load())
	}

	fmt.Printf("long lived tree of depth %d\t check: %d\n", maxDepth, check(longLived, 0, maxDepth))
}

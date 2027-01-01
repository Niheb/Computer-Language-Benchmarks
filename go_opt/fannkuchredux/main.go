// Rechenkern aus fannkuchredux.gcc-6 (contributed by Ilya Kurdyukov) nach Go
// mit simd/archsimd übertragen (GOEXPERIMENT=simd).
package main

import (
	"fmt"
	"math/bits"
	"os"
	"runtime"
	"simd/archsimd"
	"strconv"
	"sync"
	"sync/atomic"
)

const maxN = 16

var (
	masksShift [maxN][16]int8
	factorials [maxN + 1]uint64
	ramp       = [16]int8{0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15}
	// count = [d, count[0..14]]
	shiftUp = [16]int8{-128, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14}
)

func initTables() {
	old := ramp
	factorials[0] = 1
	for i := 0; i < maxN; i++ {
		// Die ersten i + 1 Elemente um eins nach links rotieren, aufbauend auf den vorigen.
		var next [16]int8
		for j := range 16 {
			k := j
			if j < i {
				k = j + 1
			} else if j == i {
				k = 0
			}
			next[j] = old[k]
		}
		old = next
		masksShift[i] = old
		factorials[i+1] = factorials[i] * uint64(i+1)
	}
}

func block(n int, start, size uint64) (checksum int64, maxFlips int) {
	rmp := archsimd.LoadInt8x16Array(&ramp)
	shift := archsimd.LoadInt8x16Array(&shiftUp)
	zero := archsimd.BroadcastInt8x16(0)
	one := archsimd.BroadcastInt8x16(1)
	current := rmp
	count := zero

	j := start
	mask := rmp.Sub(archsimd.BroadcastInt8x16(int8(n)))
	for i := n - 1; i >= 0; i-- {
		d := j / factorials[i]
		j -= d * factorials[i]
		v2 := archsimd.BroadcastInt8x16(int8(d))
		count = v2.IfElse(rmp.Equal(zero), count.PermuteOrZero(shift))
		v1 := rmp.Add(v2)
		v0 := mask.Add(v2)
		v0 = v1.IfElse(v0.Less(zero), v0)
		moved := current.PermuteOrZero(v0)
		current = moved.IfElse(mask.Less(zero), current)
		mask = mask.Add(one)
	}

	sign := int64(1)
	for left := size; left > 0; left-- {
		v2 := current
		first := current.GetElem(0)
		i := bits.TrailingZeros16(count.Sub(rmp).Less(zero).ToBits())
		iv := archsimd.BroadcastInt8x16(int8(i))
		v1 := zero.IfElse(iv.Greater(rmp), count)
		count = v1.Add(one.Masked(iv.Equal(rmp)))
		current = current.PermuteOrZero(archsimd.LoadInt8x16Array(&masksShift[i&15]))
		if first != 0 {
			flips := 0
			v3 := v2.PermuteOrZero(zero)
			for {
				d := v3.Sub(rmp)
				v3 = v2.PermuteOrZero(v3)
				v2 = v2.PermuteOrZero(rmp.IfElse(d.Less(zero), d))
				flips++
				if v3.GetElem(0) == 0 {
					break
				}
			}
			checksum += sign * int64(flips)
			maxFlips = max(maxFlips, flips)
		}
		sign = -sign
	}
	return checksum, maxFlips
}

func main() {
	n := 7
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	if n < 1 || n > maxN {
		os.Exit(1)
	}
	initTables()
	// n*(n-1) Blöcke der Größe (n-2)!, die ab n = 4 immer gerade ist.
	blocks := uint64(1)
	if n >= 4 {
		blocks = uint64(n * (n - 1))
	}
	size := factorials[n] / blocks

	var next atomic.Uint64
	var mu sync.Mutex
	var wg sync.WaitGroup
	var checksum int64
	maxFlips := 0
	for range runtime.NumCPU() {
		wg.Go(func() {
			var sum int64
			flips := 0
			for {
				b := next.Add(1) - 1
				if b >= blocks {
					break
				}
				c, m := block(n, b*size, size)
				sum += c
				flips = max(flips, m)
			}
			mu.Lock()
			checksum += sum
			maxFlips = max(maxFlips, flips)
			mu.Unlock()
		})
	}
	wg.Wait()
	fmt.Printf("%d\nPfannkuchen(%d) = %d\n", checksum, n, maxFlips)
}

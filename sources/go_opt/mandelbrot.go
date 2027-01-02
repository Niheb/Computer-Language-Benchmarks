// Optimierte Fassung: AVX mit vier Werten je Register über simd/archsimd
// (GOEXPERIMENT=simd), Rechenschema wie mandelbrot.gcc-6 (Kevin Miller).
package main

import (
	"fmt"
	"os"
	"runtime"
	"simd/archsimd"
	"strconv"
	"sync"
	"sync/atomic"
)

func mand8(cr0, cr1, ci archsimd.Float64x4, last byte) byte {
	four := archsimd.BroadcastFloat64x4(4)
	zr0, zr1, zi0, zi1 := cr0, cr1, ci, ci
	tr0, tr1 := zr0.Mul(zr0), zr1.Mul(zr1)
	ti0, ti1 := zi0.Mul(zi0), zi1.Mul(zi1)
	for range 12 {
		for range 4 {
			zi0 = zr0.Add(zr0).Mul(zi0).Add(ci)
			zr0 = tr0.Sub(ti0).Add(cr0)
			tr0 = zr0.Mul(zr0)
			ti0 = zi0.Mul(zi0)
			zi1 = zr1.Add(zr1).Mul(zi1).Add(ci)
			zr1 = tr1.Sub(ti1).Add(cr1)
			tr1 = zr1.Mul(zr1)
			ti1 = zi1.Mul(zi1)
		}
		if last == 0 {
			if tr0.Add(ti0).Greater(four).ToBits()&tr1.Add(ti1).Greater(four).ToBits() == 0xf {
				return 0
			}
		}
	}
	zi0 = zr0.Add(zr0).Mul(zi0).Add(ci)
	zr0 = tr0.Sub(ti0).Add(cr0)
	tr0 = zr0.Mul(zr0)
	ti0 = zi0.Mul(zi0)
	zi1 = zr1.Add(zr1).Mul(zi1).Add(ci)
	zr1 = tr1.Sub(ti1).Add(cr1)
	tr1 = zr1.Mul(zr1)
	ti1 = zi1.Mul(zi1)
	in0 := tr0.Add(ti0).LessEqual(four).ToBits()
	in1 := tr1.Add(ti1).LessEqual(four).ToBits()
	return in0 | in1<<4
}

func row(out []byte, y int, inv float64) {
	ci := archsimd.BroadcastFloat64x4(inv*float64(y) - 1.0)
	scale := archsimd.BroadcastFloat64x4(inv)
	off := archsimd.BroadcastFloat64x4(1.5)
	step := archsimd.BroadcastFloat64x4(8)
	lo0 := [4]float64{7, 6, 5, 4}
	lo1 := [4]float64{3, 2, 1, 0}
	x0 := archsimd.LoadFloat64x4Array(&lo0)
	x1 := archsimd.LoadFloat64x4Array(&lo1)
	last := byte(0)
	for x := range out {
		last = mand8(x0.Mul(scale).Sub(off), x1.Mul(scale).Sub(off), ci, last)
		out[x] = last
		x0 = x0.Add(step)
		x1 = x1.Add(step)
	}
}

func main() {
	size := 16000
	if len(os.Args) > 1 {
		size, _ = strconv.Atoi(os.Args[1])
	}
	size = (size + 7) &^ 7
	rowBytes := size / 8
	pixels := make([]byte, size*rowBytes)
	inv := 2.0 / float64(size)

	var next atomic.Int64
	var wg sync.WaitGroup
	for range runtime.NumCPU() {
		wg.Go(func() {
			for {
				y := int(next.Add(1) - 1)
				if y >= size {
					break
				}
				row(pixels[y*rowBytes:][:rowBytes], y, inv)
			}
			archsimd.ClearAVXUpperBits()
		})
	}
	wg.Wait()

	fmt.Printf("P4\n%d %d\n", size, size)
	if _, err := os.Stdout.Write(pixels); err != nil {
		os.Exit(1)
	}
}

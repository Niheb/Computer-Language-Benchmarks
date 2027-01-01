// Optimierte Fassung: vier Ergebniszeilen je AVX-Register, Nenner fortlaufend
// addiert (simd/archsimd, GOEXPERIMENT=simd).
package main

import (
	"fmt"
	"math"
	"os"
	"runtime"
	"simd/archsimd"
	"strconv"
	"sync"
	"sync/atomic"
)

func rows(v, out []float64, c int, transpose bool) {
	var a0, s0, r [4]float64
	for k := range 4 {
		i := c + k
		if transpose {
			a0[k] = float64(i*(i+1)/2 + 1)
			s0[k] = float64(i + 2)
		} else {
			a0[k] = float64(i*(i+1)/2 + i + 1)
			s0[k] = float64(i + 1)
		}
	}
	a := archsimd.LoadFloat64x4Array(&a0)
	step := archsimd.LoadFloat64x4Array(&s0)
	one := archsimd.BroadcastFloat64x4(1)
	sum := archsimd.BroadcastFloat64x4(0)
	for _, x := range v {
		sum = sum.Add(archsimd.BroadcastFloat64x4(x).Div(a))
		a = a.Add(step)
		step = step.Add(one)
	}
	sum.StoreArray(&r)
	copy(out[c:], r[:])
}

func mult(v, out []float64, transpose bool, workers int) {
	const grain = 64
	var next atomic.Int64
	var wg sync.WaitGroup
	for range workers {
		wg.Go(func() {
			for {
				start := int(next.Add(grain) - grain)
				if start >= len(v) {
					break
				}
				for c := start; c < min(start+grain, len(v)); c += 4 {
					rows(v, out, c, transpose)
				}
			}
			archsimd.ClearAVXUpperBits()
		})
	}
	wg.Wait()
}

func main() {
	n := 100
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	u := make([]float64, n)
	v := make([]float64, n)
	tmp := make([]float64, n)
	for i := range u {
		u[i] = 1
	}
	workers := runtime.NumCPU()
	for range 10 {
		mult(u, tmp, false, workers)
		mult(tmp, v, true, workers)
		mult(v, tmp, false, workers)
		mult(tmp, u, true, workers)
	}
	var uv, vv float64
	for i, x := range v {
		uv += u[i] * x
		vv += x * x
	}
	fmt.Printf("%0.9f\n", math.Sqrt(uv/vv))
}

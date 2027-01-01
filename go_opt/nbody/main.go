// Optimierte Fassung: je vier Körperpaare in einem AVX-Register, 1/sqrt über
// die Einzelgenauigkeits-Näherung mit Nachiteration wie in nbody.gcc-9
// (simd/archsimd, GOEXPERIMENT=simd).
package main

import (
	"fmt"
	"math"
	"os"
	"simd/archsimd"
	"strconv"
)

const (
	bodies      = 5
	pairs       = bodies * (bodies - 1) / 2
	padded      = 12
	solarMass   = 4 * math.Pi * math.Pi
	daysPerYear = 365.24
)

type body struct{ x, y, z, vx, vy, vz, m float64 }

var system = [bodies]body{
	{m: solarMass},
	{4.84143144246472090e+00, -1.16032004402742839e+00, -1.03622044471123109e-01,
		1.66007664274403694e-03 * daysPerYear, 7.69901118419740425e-03 * daysPerYear,
		-6.90460016972063023e-05 * daysPerYear, 9.54791938424326609e-04 * solarMass},
	{8.34336671824457987e+00, 4.12479856412430479e+00, -4.03523417114321381e-01,
		-2.76742510726862411e-03 * daysPerYear, 4.99852801234917238e-03 * daysPerYear,
		2.30417297573763929e-05 * daysPerYear, 2.85885980666130812e-04 * solarMass},
	{1.28943695621391310e+01, -1.51111514016986312e+01, -2.23307578892655734e-01,
		2.96460137564761618e-03 * daysPerYear, 2.37847173959480950e-03 * daysPerYear,
		-2.96589568540237556e-05 * daysPerYear, 4.36624404335156298e-05 * solarMass},
	{1.53796971148509165e+01, -2.59193146099879641e+01, 1.79258772950371181e-01,
		2.68067772490389322e-03 * daysPerYear, 1.62824170038242295e-03 * daysPerYear,
		-9.51592254519715870e-05 * daysPerYear, 5.15138902046611451e-05 * solarMass},
}

type vec = archsimd.Float64x4

// Element 0..3 von g in alle vier Plätze.
func spread(g vec) (vec, vec, vec, vec) {
	even := g.ConcatPermuteScalarsGrouped(0, 2, g)
	odd := g.ConcatPermuteScalarsGrouped(1, 3, g)
	return even.ConcatPermute128Scalars(0, 0, even), odd.ConcatPermute128Scalars(0, 0, odd),
		even.ConcatPermute128Scalars(1, 1, even), odd.ConcatPermute128Scalars(1, 1, odd)
}

// 1/r^3 * dt für vier Paare, x0..x3 sind die quadrierten Differenzen.
func magnitude(x0, x1, x2, x3, c375, c125, c1875, vdt vec) vec {
	t0 := x0.ConcatPermuteScalarsGrouped(0, 2, x1).Add(x0.ConcatPermuteScalarsGrouped(1, 3, x1))
	t1 := x2.ConcatPermuteScalarsGrouped(0, 2, x3).Add(x2.ConcatPermuteScalarsGrouped(1, 3, x3))
	s := t0.ConcatPermute128Scalars(1, 2, t1).Add(t0.ConcatPermute128Scalars(0, 3, t1))
	rs := s.ConvertToFloat32().ReciprocalSqrt().ConvertToFloat64()
	q := s.Mul(rs).Mul(rs)
	q = c375.Mul(q).Mul(q).Sub(q.Mul(c125).Sub(c1875))
	rs = rs.Mul(q)
	return rs.Mul(rs).Mul(rs.Mul(vdt))
}

// Die zehn Paare sind ausgeschrieben, weil der Go-Compiler Schleifen nicht ausrollt.
// Positionen und Geschwindigkeiten bleiben als (x, y, z, 0) in Vektorregistern.
func advance(b *[bodies]body, dt float64, steps int) {
	var p, v, mass [bodies]vec
	var tmp [4]float64
	for i := range b {
		tmp = [4]float64{b[i].x, b[i].y, b[i].z, 0}
		p[i] = archsimd.LoadFloat64x4Array(&tmp)
		tmp = [4]float64{b[i].vx, b[i].vy, b[i].vz, 0}
		v[i] = archsimd.LoadFloat64x4Array(&tmp)
		mass[i] = archsimd.BroadcastFloat64x4(b[i].m)
	}
	c375 := archsimd.BroadcastFloat64x4(0.375)
	c125 := archsimd.BroadcastFloat64x4(1.25)
	c1875 := archsimd.BroadcastFloat64x4(1.875)
	vdt := archsimd.BroadcastFloat64x4(dt)
	one := archsimd.BroadcastFloat64x4(1)
	p0, p1, p2, p3, p4 := p[0], p[1], p[2], p[3], p[4]
	v0, v1, v2, v3, v4 := v[0], v[1], v[2], v[3], v[4]
	m0, m1, m2, m3, m4 := mass[0], mass[1], mass[2], mass[3], mass[4]
	for range steps {
		r0 := p1.Sub(p0)
		r1 := p2.Sub(p0)
		r2 := p2.Sub(p1)
		r3 := p3.Sub(p0)
		r4 := p3.Sub(p1)
		r5 := p3.Sub(p2)
		r6 := p4.Sub(p0)
		r7 := p4.Sub(p1)
		r8 := p4.Sub(p2)
		r9 := p4.Sub(p3)
		r10, r11 := one, one

		x0, x1 := r0.Mul(r0), r1.Mul(r1)
		x2, x3 := r2.Mul(r2), r3.Mul(r3)
		w0, w1, w2, w3 := spread(magnitude(x0, x1, x2, x3, c375, c125, c1875, vdt))

		x0, x1 = r4.Mul(r4), r5.Mul(r5)
		x2, x3 = r6.Mul(r6), r7.Mul(r7)
		w4, w5, w6, w7 := spread(magnitude(x0, x1, x2, x3, c375, c125, c1875, vdt))

		x0, x1 = r8.Mul(r8), r9.Mul(r9)
		x2, x3 = r10.Mul(r10), r11.Mul(r11)
		w8, w9, w10, w11 := spread(magnitude(x0, x1, x2, x3, c375, c125, c1875, vdt))
		_, _ = w10, w11

		t0 := r0.Mul(w0)
		v1 = v1.Sub(t0.Mul(m0))
		v0 = v0.Add(t0.Mul(m1))
		t1 := r1.Mul(w1)
		v2 = v2.Sub(t1.Mul(m0))
		v0 = v0.Add(t1.Mul(m2))
		t2 := r2.Mul(w2)
		v2 = v2.Sub(t2.Mul(m1))
		v1 = v1.Add(t2.Mul(m2))
		t3 := r3.Mul(w3)
		v3 = v3.Sub(t3.Mul(m0))
		v0 = v0.Add(t3.Mul(m3))
		t4 := r4.Mul(w4)
		v3 = v3.Sub(t4.Mul(m1))
		v1 = v1.Add(t4.Mul(m3))
		t5 := r5.Mul(w5)
		v3 = v3.Sub(t5.Mul(m2))
		v2 = v2.Add(t5.Mul(m3))
		t6 := r6.Mul(w6)
		v4 = v4.Sub(t6.Mul(m0))
		v0 = v0.Add(t6.Mul(m4))
		t7 := r7.Mul(w7)
		v4 = v4.Sub(t7.Mul(m1))
		v1 = v1.Add(t7.Mul(m4))
		t8 := r8.Mul(w8)
		v4 = v4.Sub(t8.Mul(m2))
		v2 = v2.Add(t8.Mul(m4))
		t9 := r9.Mul(w9)
		v4 = v4.Sub(t9.Mul(m3))
		v3 = v3.Add(t9.Mul(m4))

		p0 = p0.Add(v0.Mul(vdt))
		p1 = p1.Add(v1.Mul(vdt))
		p2 = p2.Add(v2.Mul(vdt))
		p3 = p3.Add(v3.Mul(vdt))
		p4 = p4.Add(v4.Mul(vdt))
	}
	p = [bodies]vec{p0, p1, p2, p3, p4}
	v = [bodies]vec{v0, v1, v2, v3, v4}
	for i := range b {
		p[i].StoreArray(&tmp)
		b[i].x, b[i].y, b[i].z = tmp[0], tmp[1], tmp[2]
		v[i].StoreArray(&tmp)
		b[i].vx, b[i].vy, b[i].vz = tmp[0], tmp[1], tmp[2]
	}
	archsimd.ClearAVXUpperBits()
}

func energy(b *[bodies]body) float64 {
	e := 0.0
	for i := range b {
		p := &b[i]
		e += 0.5 * p.m * (p.vx*p.vx + p.vy*p.vy + p.vz*p.vz)
	}
	for i := 1; i < bodies; i++ {
		for j := 0; j < i; j++ {
			dx, dy, dz := b[i].x-b[j].x, b[i].y-b[j].y, b[i].z-b[j].z
			e -= b[i].m * b[j].m / math.Sqrt(dx*dx+dy*dy+dz*dz)
		}
	}
	return e
}

func main() {
	n := 1000
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	b := system
	var px, py, pz float64
	for _, p := range b {
		px += p.vx * p.m
		py += p.vy * p.m
		pz += p.vz * p.m
	}
	b[0].vx, b[0].vy, b[0].vz = -px/solarMass, -py/solarMass, -pz/solarMass

	fmt.Printf("%.9f\n", energy(&b))
	advance(&b, 0.01, n)
	fmt.Printf("%.9f\n", energy(&b))
}

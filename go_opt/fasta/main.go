// Optimierte Fassung: Die LCG (mod 139968) hat die volle Periode 139968.
// Die Zufallsfolgen werden einmal pro Periode erzeugt und als Zeilenblöcke
// (Breite 60) wiederholt ausgegeben; die ALU-Folge ebenso als Zyklusblock.
package main

import (
	"os"
	"strconv"
)

const (
	im      = 139968
	ia      = 3877
	ic      = 29573
	seed0   = 42
	lineLen = 60
)

const alu = "GGCCGGGCGCGGTGGCTCACGCCTGTAATCCCAGCACTTTGG" +
	"GAGGCCGAGGCGGGCGGATCACCTGAGGTCAGGAGTTCGAGA" +
	"CCAGCCTGGCCAACATGGTGAAACCCCGTCTCTACTAAAAAT" +
	"ACAAAAATTAGCCGGGCGTGGTGGCGCGCGCCTGTAATCCCA" +
	"GCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAACCCGGG" +
	"AGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTGCACTCC" +
	"AGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAA"

func writeAll(b []byte) {
	for len(b) > 0 {
		n, err := os.Stdout.Write(b)
		if err != nil || n <= 0 {
			os.Exit(1)
		}
		b = b[n:]
	}
}

func gcd(a, b int64) int64 {
	for b != 0 {
		a, b = b, a%b
	}
	return a
}

func buildHash(symbols string, probability []float32) *[im]byte {
	var hash [im]byte
	sum := probability[0]
	j := 0
	for i := 0; i < im; i++ {
		if float32(1.0*float64(i)/im) >= sum {
			j++
			if j < len(probability) {
				sum += probability[j]
			}
		}
		hash[i] = symbols[j]
	}
	return &hash
}

func genPeriod(hash *[im]byte, startSeed uint32) []byte {
	period := make([]byte, im)
	s := uint64(startSeed)
	for i := 0; i < im; i++ {
		s = (s*ia + ic) % im
		period[i] = hash[s]
	}
	return period
}

func advanceSeed(seed uint32, steps int64) uint32 {
	s := uint64(seed)
	for i := int64(0); i < steps%im; i++ {
		s = (s*ia + ic) % im
	}
	return uint32(s)
}

func writeSequence(period []byte, total int64) {
	plen := int64(len(period))
	clen := plen / gcd(plen, lineLen) * lineLen
	lines := clen / lineLen
	block := make([]byte, lines*(lineLen+1))
	for l := int64(0); l < lines; l++ {
		dst := block[l*(lineLen+1):]
		base := l * lineLen
		for j := 0; j < lineLen; j++ {
			dst[j] = period[(base+int64(j))%plen]
		}
		dst[lineLen] = '\n'
	}
	full := total / clen
	for i := int64(0); i < full; i++ {
		writeAll(block)
	}
	rem := total % clen
	fullLines := rem / lineLen
	partial := rem % lineLen
	if fullLines > 0 {
		writeAll(block[:fullLines*(lineLen+1)])
	}
	if partial > 0 {
		off := fullLines * (lineLen + 1)
		writeAll(block[off : off+partial])
		writeAll([]byte{'\n'})
	}
}

func main() {
	n := int64(1000)
	if len(os.Args) > 1 {
		v, _ := strconv.ParseInt(os.Args[1], 10, 64)
		n = v
	}
	iubPeriod := genPeriod(buildHash("acgtBDHKMNRSVWY", []float32{0.27, 0.12, 0.12, 0.27,
		0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02}), seed0)
	seed2 := advanceSeed(seed0, n*3)
	homoPeriod := genPeriod(buildHash("acgt", []float32{0.3029549426680, 0.1979883004921,
		0.1975473066391, 0.3015094502008}), seed2)

	writeAll([]byte(">ONE Homo sapiens alu\n"))
	writeSequence([]byte(alu), n*2)
	writeAll([]byte(">TWO IUB ambiguity codes\n"))
	writeSequence(iubPeriod, n*3)
	writeAll([]byte(">THREE Homo sapiens frequency\n"))
	writeSequence(homoPeriod, n*5)
}

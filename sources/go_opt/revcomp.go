// Optimierte Fassung: AVX2 mit 32 Byte je Schritt (simd/archsimd,
// GOEXPERIMENT=simd), Blöcke parallel umgedreht und in Reihenfolge geschrieben.
// Wie die C-Fassung setzt sie Zeilen mit 60 Zeichen voraus.
package main

import (
	"bytes"
	"io"
	"os"
	"runtime"
	"simd/archsimd"
)

const (
	lineLen    = 60
	chunkLines = 1024
)

var (
	lowTable = [32]uint8{0, 'T', 'V', 'G', 'H', 0, 0, 'C', 'D', 0, '\n', 'M', 0, 'K', 'N', 0,
		0, 'T', 'V', 'G', 'H', 0, 0, 'C', 'D', 0, '\n', 'M', 0, 'K', 'N', 0}
	highTable = [32]uint8{0, 0, 'Y', 'S', 'A', 'A', 'B', 'W', 0, 'R', 0, 0, 0, 0, 0, 0,
		0, 0, 'Y', 'S', 'A', 'A', 'B', 'W', 0, 'R', 0, 0, 0, 0, 0, 0}
	reverse = [32]int8{15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0,
		15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0}
	complement [256]byte
)

// Schreibt das umgedrehte Komplement von src nach dst (gleiche Länge).
func reverseComplement(dst, src []byte) {
	n := len(src)
	i := 0
	if n >= 32 {
		low := archsimd.LoadUint8x32Array(&lowTable)
		high := archsimd.LoadUint8x32Array(&highTable)
		rev := archsimd.LoadInt8x32Array(&reverse)
		five := archsimd.BroadcastUint8x32(31)
		fifteen := archsimd.BroadcastInt8x32(15)
		for ; i+32 <= n; i += 32 {
			v := archsimd.LoadUint8x32(src[n-i-32 : n-i])
			v = v.ConcatPermute128Scalars(1, 0, v).PermuteOrZeroGrouped(rev).And(five)
			idx := v.BitsToInt8()
			l := low.PermuteOrZeroGrouped(idx)
			h := high.PermuteOrZeroGrouped(idx)
			h.IfElse(idx.Greater(fifteen), l).Store(dst[i : i+32])
		}
	}
	for ; i < n; i++ {
		dst[i] = complement[src[n-1-i]]
	}
}

// Erzeugt die Ausgabezeilen first..last-1 einer Sequenz aus body.
func chunk(out, body []byte, bases, first, last int) []byte {
	out = out[:0]
	for line := first; line < last; line++ {
		hi := bases - line*lineLen
		lo := max(hi-lineLen, 0)
		from := lo + lo/lineLen
		to := hi - 1 + (hi-1)/lineLen + 1
		pos := len(out)
		out = out[:pos+hi-lo+1]
		// Höchstens ein Zeilenumbruch liegt im Eingabebereich.
		split := (lo/lineLen+1)*(lineLen+1) - 1
		if split < to {
			right := body[split+1 : to]
			reverseComplement(out[pos:pos+len(right)], right)
			reverseComplement(out[pos+len(right):pos+hi-lo], body[from:split])
		} else {
			reverseComplement(out[pos:pos+hi-lo], body[from:to])
		}
		out[pos+hi-lo] = '\n'
	}
	archsimd.ClearAVXUpperBits()
	return out
}

func write(b []byte) {
	if _, err := os.Stdout.Write(b); err != nil {
		os.Exit(1)
	}
}

func process(body []byte) {
	length := len(body)
	if length > 0 && body[length-1] == '\n' {
		length--
	}
	if length == 0 {
		return
	}
	bases := length - length/(lineLen+1)
	lines := (bases + lineLen - 1) / lineLen
	queue := make(chan chan []byte, runtime.NumCPU())
	// Die Ausgabepuffer werden wiederverwendet.
	free := make(chan []byte, 2*runtime.NumCPU())
	for range cap(free) {
		free <- make([]byte, 0, chunkLines*(lineLen+1))
	}
	go func() {
		for first := 0; first < lines; first += chunkLines {
			out := <-free
			c := make(chan []byte, 1)
			queue <- c
			go func() { c <- chunk(out, body, bases, first, min(first+chunkLines, lines)) }()
		}
		close(queue)
	}()
	for c := range queue {
		out := <-c
		write(out)
		free <- out
	}
}

func main() {
	from := "ACGTUMRWSYKVHDBNacgtumrwsykvhdbn\n"
	to := "TGCAAKYWSRMBDHVNTGCAAKYWSRMBDHVN\n"
	for i := range len(from) {
		complement[from[i]] = to[i]
	}

	var input []byte
	if info, err := os.Stdin.Stat(); err == nil && info.Mode().IsRegular() {
		input = make([]byte, info.Size())
		if _, err := io.ReadFull(os.Stdin, input); err != nil {
			os.Exit(1)
		}
	} else {
		input, _ = io.ReadAll(os.Stdin)
	}

	for len(input) > 0 {
		header := bytes.IndexByte(input, '\n')
		if header < 0 {
			break
		}
		write(input[:header+1])
		input = input[header+1:]
		end := bytes.IndexByte(input, '>')
		if end < 0 {
			end = len(input)
		}
		process(input[:end])
		input = input[end:]
	}
}

// Optimierte Fassung: Ein paralleler Durchlauf über die gemappte Eingabe
// zählt 1-/2-Mer-Häufigkeiten und die fünf Query-Folgen gleichzeitig
// (Prefix-State-Machine); die Eingabe wird nicht kopiert.
package main

import (
	"bytes"
	"cmp"
	"fmt"
	"io"
	"os"
	"runtime"
	"slices"
	"strings"
	"sync"
	"syscall"
)

var target = [18]byte{2, 2, 3, 0, 3, 3, 3, 3, 0, 0, 3, 3, 3, 0, 3, 0, 2, 3}
const k3GGT = 43

type worker struct {
	c1    [4]uint64
	c2    [16]uint64
	q     [5]uint64
	bases uint64
}

var baseTable [256]byte

func loadInput() ([]byte, bool) {
	if st, err := os.Stdin.Stat(); err == nil && st.Mode().IsRegular() && st.Size() > 0 {
		data, err := syscall.Mmap(0, 0, int(st.Size()), syscall.PROT_READ, syscall.MAP_PRIVATE)
		if err == nil {
			return data, true
		}
	}
	data, _ := io.ReadAll(os.Stdin)
	return data, false
}

func findSeqStart(data []byte) int {
	needle := []byte(">THREE")
	pos := 0
	for pos < len(data) {
		i := bytes.Index(data[pos:], needle)
		if i < 0 {
			return 0
		}
		i += pos
		nl := bytes.IndexByte(data[i:], '\n')
		if nl < 0 {
			return len(data)
		}
		return i + nl + 1
	}
	return 0
}

func scan(data []byte, seqStart, start, stop int) worker {
	var w worker
	var pre [18]byte
	npre := 0
	for p := start; p > seqStart && npre < 18; {
		p--
		c := baseTable[data[p]]
		if c < 4 {
			pre[npre] = c
			npre++
		}
	}
	var progress int
	var k2, k3 uint32
	var seen uint64
	for j := npre - 1; j >= 0; j-- {
		c := pre[j]
		k2 = ((k2 << 2) | uint32(c)) & 15
		seen++
		if progress != 0 {
			if c == target[progress] {
				progress++
				if progress == 18 {
					progress = 0
				}
			} else {
				progress = 0
			}
		}
		k3 = ((k3 << 2) | uint32(c)) & 63
		if k3 == k3GGT {
			progress = 3
		}
	}
	for _, b := range data[start:stop] {
		c := baseTable[b]
		if c >= 4 {
			continue
		}
		w.bases++
		w.c1[c]++
		k2 = ((k2 << 2) | uint32(c)) & 15
		seen++
		if seen >= 2 {
			w.c2[k2]++
		}
		if progress != 0 {
			if c == target[progress] {
				progress++
				switch progress {
				case 4:
					w.q[1]++
				case 6:
					w.q[2]++
				case 12:
					w.q[3]++
				case 18:
					w.q[4]++
					progress = 0
				}
			} else {
				progress = 0
			}
		}
		k3 = ((k3 << 2) | uint32(c)) & 63
		if k3 == k3GGT {
			w.q[0]++
			progress = 3
		}
	}
	return w
}

func frequencies(counts []uint64, length int, k int) string {
	type slot struct{ key, count uint64 }
	maxkey := 4
	if k == 2 {
		maxkey = 16
	}
	found := make([]slot, 0, maxkey)
	for key := 0; key < maxkey; key++ {
		if counts[key] != 0 {
			found = append(found, slot{uint64(key), counts[key]})
		}
	}
	slices.SortFunc(found, func(a, b slot) int {
		return cmp.Or(cmp.Compare(b.count, a.count), cmp.Compare(a.key, b.key))
	})
	var out strings.Builder
	name := make([]byte, k)
	for _, s := range found {
		key := s.key
		for j := k - 1; j >= 0; j, key = j-1, key>>2 {
			name[j] = "ACGT"[key&3]
		}
		fmt.Fprintf(&out, "%s %.3f\n", name, float32(100)*float32(s.count)/float32(length-k+1))
	}
	return out.String()
}

func main() {
	for c := range 256 {
		baseTable[c] = 4
	}
	for _, p := range []struct {
		c byte
		v byte
	}{{'A', 0}, {'a', 0}, {'C', 1}, {'c', 1}, {'G', 2}, {'g', 2}, {'T', 3}, {'t', 3}} {
		baseTable[p.c] = p.v
	}
	data, mapped := loadInput()
	seqStart := findSeqStart(data)
	total := len(data) - seqStart
	nthreads := runtime.NumCPU()
	if nthreads < 1 {
		nthreads = 1
	}
	if total/4096+1 < nthreads {
		nthreads = total/4096 + 1
	}
	results := make([]worker, nthreads)
	var wg sync.WaitGroup
	for tid := 0; tid < nthreads; tid++ {
		start := seqStart + total*tid/nthreads
		stop := seqStart + total*(tid+1)/nthreads
		wg.Add(1)
		go func(tid, start, stop int) {
			defer wg.Done()
			results[tid] = scan(data, seqStart, start, stop)
		}(tid, start, stop)
	}
	wg.Wait()
	var acc worker
	for _, w := range results {
		for i := 0; i < 4; i++ {
			acc.c1[i] += w.c1[i]
		}
		for i := 0; i < 16; i++ {
			acc.c2[i] += w.c2[i]
		}
		for i := 0; i < 5; i++ {
			acc.q[i] += w.q[i]
		}
		acc.bases += w.bases
	}
	if mapped {
		syscall.Munmap(data)
	}
	queries := []string{"GGT", "GGTA", "GGTATT", "GGTATTTTAATT", "GGTATTTTAATTTATAGT"}
	out := [7]string{
		frequencies(acc.c1[:], int(acc.bases), 1),
		frequencies(acc.c2[:], int(acc.bases), 2),
	}
	for i := 0; i < 5; i++ {
		out[i+2] = fmt.Sprintf("%d\t%s", acc.q[i], queries[i])
	}
	for _, s := range out {
		fmt.Println(s)
	}
}

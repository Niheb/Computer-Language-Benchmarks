// Optimierte Fassung: PCRE2 mit JIT (wie in C, C++, Rust und Blood) statt der
// PCRE1-Bindung; die Such- und Ersetzungsschleifen laufen in Go.
package main

/*
#cgo LDFLAGS: -lpcre2-8
#define PCRE2_CODE_UNIT_WIDTH 8
#include <pcre2.h>
#cgo noescape matches
#cgo nocallback matches

// Sammelt bis zu max Treffer ab *pos ein, damit nicht jeder Treffer einen
// eigenen (in Go teuren) cgo-Aufruf kostet.
static int matches(const pcre2_code_8 *code, const uint8_t *s, size_t len, size_t *pos,
                   pcre2_match_data_8 *md, pcre2_match_context_8 *ctx, size_t *out, int max) {
	const PCRE2_SIZE *o = pcre2_get_ovector_pointer_8(md);
	int n = 0;
	while (n < max && pcre2_jit_match_8(code, s, len, *pos, 0, md, ctx) >= 0) {
		out[2 * n] = o[0];
		out[2 * n + 1] = o[1];
		*pos = o[1];
		n++;
	}
	return n;
}
*/
import "C"

import (
	"fmt"
	"io"
	"os"
	"sync"
	"unsafe"
)

type matcher struct {
	code  *C.pcre2_code_8
	data  *C.pcre2_match_data_8
	ctx   *C.pcre2_match_context_8
	stack *C.pcre2_jit_stack_8
	found [2 * batch]C.size_t
}

const batch = 1024

func compile(pattern string) *matcher {
	b := []byte(pattern)
	var errCode C.int
	var errOff C.size_t
	m := &matcher{code: C.pcre2_compile_8((*C.uint8_t)(unsafe.Pointer(&b[0])), C.size_t(len(b)), 0, &errCode, &errOff, nil)}
	C.pcre2_jit_compile_8(m.code, C.PCRE2_JIT_COMPLETE)
	m.ctx = C.pcre2_match_context_create_8(nil)
	m.stack = C.pcre2_jit_stack_create_8(16384, 65536, nil)
	C.pcre2_jit_stack_assign_8(m.ctx, nil, unsafe.Pointer(m.stack))
	m.data = C.pcre2_match_data_create_8(16, nil)
	return m
}

// Ruft f für jeden Treffer in s auf.
func (m *matcher) each(s []byte, f func(start, end int)) {
	p := (*C.uint8_t)(unsafe.SliceData(s))
	var pos C.size_t
	for {
		n := int(C.matches(m.code, p, C.size_t(len(s)), &pos, m.data, m.ctx, &m.found[0], batch))
		for i := range n {
			f(int(m.found[2*i]), int(m.found[2*i+1]))
		}
		if n < batch {
			return
		}
	}
}

func (m *matcher) close() {
	C.pcre2_match_data_free_8(m.data)
	C.pcre2_jit_stack_free_8(m.stack)
	C.pcre2_match_context_free_8(m.ctx)
	C.pcre2_code_free_8(m.code)
}

func replace(pattern, replacement string, src, dst []byte) []byte {
	m := compile(pattern)
	defer m.close()
	pos := 0
	m.each(src, func(start, end int) {
		dst = append(dst, src[pos:start]...)
		dst = append(dst, replacement...)
		pos = end
	})
	return append(dst, src[pos:]...)
}

func main() {
	var input []byte
	if info, err := os.Stdin.Stat(); err == nil && info.Mode().IsRegular() {
		input = make([]byte, info.Size())
		if _, err := io.ReadFull(os.Stdin, input); err != nil {
			os.Exit(1)
		}
	} else {
		input, _ = io.ReadAll(os.Stdin)
	}
	inputLen := len(input)
	seq := replace(">.*\\n|\\n", "", input, make([]byte, 0, inputLen))

	counts := []string{
		"agggtaaa|tttaccct",
		"[cgt]gggtaaa|tttaccc[acg]",
		"a[act]ggtaaa|tttacc[agt]t",
		"ag[act]gtaaa|tttac[agt]ct",
		"agg[act]taaa|ttta[agt]cct",
		"aggg[acg]aaa|ttt[cgt]ccct",
		"agggt[cgt]aa|tt[acg]accct",
		"agggta[cgt]a|t[acg]taccct",
		"agggtaa[cgt]|[acg]ttaccct",
	}
	substitutions := [][2]string{
		{"tHa[Nt]", "<4>"},
		{"aND|caN|Ha[DS]|WaS", "<3>"},
		{"a[NSt]|BY", "<2>"},
		{"<[^>]*>", "|"},
		{"\\|[^|][^|]*\\|", "-"},
	}

	var wg sync.WaitGroup
	final := 0
	wg.Go(func() {
		src := seq
		var dst, spare []byte
		spare = make([]byte, 0, len(seq))
		for i, s := range substitutions {
			dst = replace(s[0], s[1], src, spare[:0])
			if i == 0 {
				spare = make([]byte, 0, len(seq))
			} else {
				spare = src
			}
			src = dst
		}
		final = len(src)
	})

	found := make([]int, len(counts))
	for i, pattern := range counts {
		wg.Go(func() {
			m := compile(pattern)
			defer m.close()
			m.each(seq, func(_, _ int) { found[i]++ })
		})
	}
	wg.Wait()

	for i, pattern := range counts {
		fmt.Printf("%s %d\n", pattern, found[i])
	}
	fmt.Printf("\n%d\n%d\n%d\n", inputLen, len(seq), final)
}

//@note The hash of 64 bits is a few lines of its own, so the program needs no package. bits.LeadingZeros64 counts the zeros before the first 1.
//@varies The hash function is another one than in Python, so the errors are other ones. The seed is chosen so that they are of a similar size.
package main

import (
	"fmt"
	"math"
	"math/bits"
)

const seed = 762

// hash makes 64 bits of a text: FNV-1a, and then the bits are mixed once more. Every seed gives another hash function.
func hash(text string) uint64 {
	h := uint64(0xcbf29ce484222325) ^ seed
	for i := range len(text) {
		h = (h ^ uint64(text[i])) * 0x100000001b3
	}
	h = (h ^ h>>33) * 0xff51afd7ed558ccd
	h = (h ^ h>>33) * 0xc4ceb9fe1a85ec53
	return h ^ h>>33
}

type HyperLogLog struct {
	b, m int
	reg  []int
}

func New(b int) *HyperLogLog {
	return &HyperLogLog{b: b, m: 1 << b, reg: make([]int, 1<<b)}
}

func (l *HyperLogLog) Add(item string) {
	h := hash(item)
	i := h >> (64 - l.b)                                 // the first b bits choose the register
	rank := min(bits.LeadingZeros64(h<<l.b), 64-l.b) + 1 // place of the first 1 in the rest
	l.reg[i] = max(l.reg[i], rank)
}

func (l *HyperLogLog) Count() int {
	m, sum, empty := float64(l.m), 0.0, 0.0
	for _, r := range l.reg {
		sum += math.Pow(2, float64(-r))
		if r == 0 {
			empty++
		}
	}
	e := 0.7213 / (1 + 1.079/m) * m * m / sum
	if e <= 2.5*m && empty > 0 {
		e = m * math.Log(m/empty)
	}
	return int(math.Round(e))
}

func (l *HyperLogLog) Merge(other *HyperLogLog) *HyperLogLog {
	both := New(l.b)
	for i := range both.reg {
		both.reg[i] = max(l.reg[i], other.reg[i])
	}
	return both
}

func visitor(i int) string { return fmt.Sprintf("visitor%d", i) }

func main() {
	for _, b := range []int{7, 11, 14} {
		h, line, done := New(b), "", 0
		for _, n := range []int{100, 1_000, 10_000, 100_000} {
			for ; done < n; done++ {
				h.Add(visitor(done))
			}
			line += fmt.Sprintf(" %+6.2f%%", 100*float64(h.Count()-n)/float64(n))
		}
		name := fmt.Sprint(h.m)
		if h.m >= 1000 {
			name = fmt.Sprintf("%d,%03d", h.m/1000, h.m%1000)
		}
		fmt.Printf("%6s registers, normal error %.2f%%:  off by%s\n", name, 104/math.Sqrt(float64(h.m)), line)
	}

	monday, tuesday := New(11), New(11)
	for i := range 30_000 {
		monday.Add(visitor(i))
		tuesday.Add(visitor(i + 20_000)) // 10,000 came on both days
	}
	fmt.Println("monday", monday.Count(), " tuesday", tuesday.Count(),
		" both days together", monday.Merge(tuesday).Count(), "(truth 50000)")
	for i := range 30_000 {
		monday.Add(visitor(i))
	}
	fmt.Println("all of monday's visitors once more:", monday.Count())
}

// 3.8 Sketches: Bloom, count-min and HyperLogLog
// Assignment: Count with registers. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-registers.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"math"
	"slices"
	"strings"
)

func Add(regs []int, bits string, b int) []int {
	i := 0
	for _, bit := range bits[:b] {
		i = 2*i + int(bit-'0')
	}
	rank := strings.Index(bits[b:]+"1", "1") + 1 // the 1 at the end stands for the case that there is none
	out := slices.Clone(regs)
	out[i] = max(out[i], rank)
	return out
}

func Merge(x, y []int) []int {
	out := make([]int, len(x))
	for i := range x {
		out[i] = max(x[i], y[i])
	}
	return out
}

func Estimate(regs []int, alpha float64) float64 {
	m, empty, sum := float64(len(regs)), 0.0, 0.0
	for _, r := range regs {
		sum += math.Pow(2, float64(-r))
		if r == 0 {
			empty++
		}
	}
	e := alpha * m * m / sum
	if e <= 2.5*m && empty > 0 {
		e = m * math.Log(m/empty)
	}
	return math.Round(e*10) / 10
}

func bbCheck(call, want string, test func() any) {
	defer func() {
		if problem := recover(); problem != nil {
			bfmt.Println("FAIL", call, "stopped with", problem)
		}
	}()
	var text bbytes.Buffer
	pen := bjson.NewEncoder(&text)
	pen.SetEscapeHTML(false)
	if problem := pen.Encode(test()); problem != nil {
		bfmt.Println("FAIL", call, "stopped with", problem)
		return
	}
	got := bstrings.TrimSpace(text.String())
	if got == want {
		bfmt.Println("PASS", call)
	} else {
		bfmt.Println("FAIL", call, "should give", want, "but it gave", got)
	}
}

func main() {
	bbCheck("Add([]int{0, 0, 0, 0}, \"10001\", 2)", "[0,0,3,0]", func() any {
		return Add([]int{0, 0, 0, 0}, "10001", 2)
	})
	bbCheck("Add([]int{0, 0, 5, 0}, \"10001\", 2)", "[0,0,5,0]", func() any {
		return Add([]int{0, 0, 5, 0}, "10001", 2)
	})
	bbCheck("Add([]int{0, 0}, \"0000\", 1)", "[4,0]", func() any {
		return Add([]int{0, 0}, "0000", 1)
	})
	bbCheck("Merge([]int{1, 4, 0}, []int{2, 3, 0})", "[2,4,0]", func() any {
		return Merge([]int{1, 4, 0}, []int{2, 3, 0})
	})
	bbCheck("Estimate([]int{1, 0, 0, 2}, 0.7)", "2.8", func() any {
		return Estimate([]int{1, 0, 0, 2}, 0.7)
	})
	bbCheck("Estimate([]int{3, 2, 4, 2}, 0.5)", "11.6", func() any {
		return Estimate([]int{3, 2, 4, 2}, 0.5)
	})
	bbCheck("Estimate([]int{4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3}, 0.673)", "113", func() any {
		return Estimate([]int{4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3}, 0.673)
	})
}

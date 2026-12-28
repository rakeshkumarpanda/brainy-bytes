// 3.8 Sketches: Bloom, count-min and HyperLogLog
// Assignment: Count with registers. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-registers.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func Add(regs []int, bits string, b int) []int {
	// your code here
	return regs
}

func Merge(x, y []int) []int {
	// your code here
	return x
}

func Estimate(regs []int, alpha float64) float64 {
	// your code here
	return 0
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

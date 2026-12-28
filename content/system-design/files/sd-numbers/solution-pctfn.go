// 1.3 Latency numbers, percentiles and estimation
// Assignment: Nearest rank percentile. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-pctfn.go.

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
)

func percentile(values []int, p int) int {
	ordered := slices.Clone(values)
	slices.Sort(ordered)
	rank := int(math.Ceil(float64(p*len(ordered)) / 100))
	if rank < 1 {
		rank = 1
	}
	return ordered[rank-1]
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
	bbCheck("percentile([]int{12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 50)", "13", func() any {
		return percentile([]int{12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 50)
	})
	bbCheck("percentile([]int{12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 95)", "480", func() any {
		return percentile([]int{12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 95)
	})
	bbCheck("percentile([]int{5, 1, 3}, 99)", "5", func() any {
		return percentile([]int{5, 1, 3}, 99)
	})
	bbCheck("percentile([]int{7, 9}, 0)", "7", func() any {
		return percentile([]int{7, 9}, 0)
	})
}

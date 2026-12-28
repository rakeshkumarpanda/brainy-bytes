// 1.3 Latency numbers, percentiles and estimation
// Assignment: From users to peak requests. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-peakfn.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "math"

func peakQPS(dau, actionsEach int, peakFactor float64) int {
	perDay := dau * actionsEach
	return int(math.Round(float64(perDay) / 86_400 * peakFactor))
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
	bbCheck("peakQPS(50_000_000, 2, 3)", "3472", func() any {
		return peakQPS(50_000_000, 2, 3)
	})
	bbCheck("peakQPS(86_400, 1, 1)", "1", func() any {
		return peakQPS(86_400, 1, 1)
	})
	bbCheck("peakQPS(1_000_000, 10, 2)", "231", func() any {
		return peakQPS(1_000_000, 10, 2)
	})
	bbCheck("peakQPS(200_000_000, 40, 3)", "277778", func() any {
		return peakQPS(200_000_000, 40, 3)
	})
}

// 7.1 Observability: seeing inside a running system
// Assignment: A percentile from buckets. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-quantile.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "math"

// quantile gives the value and true, or 0 and false if there are no values.
func quantile(q float64, bounds, counts []float64) (float64, bool) {
	rank := q * counts[len(counts)-1]
	low, below := 0.0, 0.0
	for i, n := range counts {
		if n >= rank && n > 0 {
			value := low + (bounds[i]-low)*(rank-below)/(n-below)
			return math.Round(value*10) / 10, true
		}
		low, below = bounds[i], n
	}
	return 0, false
}

// show writes the result for the tests, and nil stands for no value.
func show(value float64, ok bool) any {
	if !ok {
		return nil
	}
	return value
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
	bbCheck("show(quantile(0.99, []float64{25, 50, 100, 500, 1000}, []float64{1178, 1180, 1180, 1180, 1200}))", "700", func() any {
		return show(quantile(0.99, []float64{25, 50, 100, 500, 1000}, []float64{1178, 1180, 1180, 1180, 1200}))
	})
	bbCheck("show(quantile(0.5, []float64{100, 200}, []float64{50, 100}))", "100", func() any {
		return show(quantile(0.5, []float64{100, 200}, []float64{50, 100}))
	})
	bbCheck("show(quantile(0.75, []float64{100, 200}, []float64{50, 100}))", "150", func() any {
		return show(quantile(0.75, []float64{100, 200}, []float64{50, 100}))
	})
	bbCheck("show(quantile(0.5, []float64{100}, []float64{0}))", "null", func() any {
		return show(quantile(0.5, []float64{100}, []float64{0}))
	})
	bbCheck("show(quantile(0.1, []float64{10, 20}, []float64{100, 100}))", "1", func() any {
		return show(quantile(0.1, []float64{10, 20}, []float64{100, 100}))
	})
}

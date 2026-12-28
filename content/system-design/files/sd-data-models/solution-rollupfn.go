// 3.2 Choosing a data model
// Assignment: A rollup that can be summed again. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-rollupfn.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "math"

type point struct{ time, value int }

// A window holds four numbers: count, low, high and total.
type window [4]int

func rollup(points []point, seconds int) map[int]window {
	windows := map[int]window{}
	for _, p := range points {
		start := p.time / seconds * seconds
		w, ok := windows[start]
		if !ok {
			w = window{0, p.value, p.value, 0}
		}
		windows[start] = window{w[0] + 1, min(w[1], p.value), max(w[2], p.value), w[3] + p.value}
	}
	return windows
}

// average returns nil for an empty map, that is why the result is a pointer.
func average(windows map[int]window) *float64 {
	if len(windows) == 0 {
		return nil
	}
	count, total := 0, 0
	for _, w := range windows {
		count += w[0]
		total += w[3]
	}
	result := math.Round(float64(total)/float64(count)*100) / 100
	return &result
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
	bbCheck("rollup([]point{{0, 10}, {30, 20}, {75, 60}}, 60)", "{\"0\":[2,10,20,30],\"60\":[1,60,60,60]}", func() any {
		return rollup([]point{{0, 10}, {30, 20}, {75, 60}}, 60)
	})
	bbCheck("average(rollup([]point{{0, 10}, {30, 20}, {75, 60}}, 60))", "30", func() any {
		return average(rollup([]point{{0, 10}, {30, 20}, {75, 60}}, 60))
	})
	bbCheck("average(rollup([]point{{5, 1}, {6, 2}, {7, 3}, {100, 10}}, 10))", "4", func() any {
		return average(rollup([]point{{5, 1}, {6, 2}, {7, 3}, {100, 10}}, 10))
	})
	bbCheck("average(nil)", "null", func() any {
		return average(nil)
	})
}

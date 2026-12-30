// 3.2 Choosing a data model
// Assignment: A rollup that can be summed again. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-rollupfn.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type point struct{ time, value int }

// A window holds four numbers: count, low, high and total.
type window [4]int

func rollup(points []point, seconds int) map[int]window {
	// your code here
	return nil
}

// average returns nil for an empty map, that is why the result is a pointer.
func average(windows map[int]window) *float64 {
	// your code here
	wrong := -1.0
	return &wrong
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

// 8.15 Staff level design
// Assignment: The longest chain. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-chain.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

type piece struct {
	weeks int
	needs []string
}

// programme returns -1 as the end if pieces wait for each other in a circle.
func programme(work map[string]piece) (end int, critical []string) {
	critical = []string{}
	ends := map[string]int{}
	var order []string // needs always stand before the piece that waits for them
	for len(order) < len(work) {
		before := len(order)
		for n, p := range work {
			if _, done := ends[n]; done {
				continue
			}
			start, ready := 0, true
			for _, x := range p.needs {
				e, done := ends[x]
				start = max(start, e)
				ready = ready && done
			}
			if ready {
				ends[n] = start + p.weeks
				end = max(end, ends[n])
				order = append(order, n)
			}
		}
		if len(order) == before {
			return -1, critical
		}
	}
	latest := map[string]int{}
	for _, n := range order {
		latest[n] = end
	}
	slices.Reverse(order)
	for _, n := range order {
		for _, x := range work[n].needs {
			latest[x] = min(latest[x], latest[n]-work[n].weeks)
		}
		if latest[n] == ends[n] { // all pieces that wait for n have been looked at before
			critical = append(critical, n)
		}
	}
	slices.Sort(critical)
	return end, critical
}

// both puts the two results into one list, so that a test can compare them. The tests print -1 as null.
func both(end int, critical []string) []any {
	if end == -1 {
		return []any{nil, critical}
	}
	return []any{end, critical}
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
	bbCheck("both(programme(map[string]piece{\"a\": {4, nil}, \"b\": {6, []string{\"a\"}}, \"c\": {9, []string{\"a\"}}, \"d\": {5, []string{\"b\"}}, \"e\": {3, []string{\"c\", \"d\"}}}))", "[18,[\"a\",\"b\",\"d\",\"e\"]]", func() any {
		return both(programme(map[string]piece{"a": {4, nil}, "b": {6, []string{"a"}}, "c": {9, []string{"a"}}, "d": {5, []string{"b"}}, "e": {3, []string{"c", "d"}}}))
	})
	bbCheck("both(programme(map[string]piece{\"end\": {1, []string{\"x\", \"y\"}}, \"x\": {2, nil}, \"y\": {2, nil}}))", "[3,[\"end\",\"x\",\"y\"]]", func() any {
		return both(programme(map[string]piece{"end": {1, []string{"x", "y"}}, "x": {2, nil}, "y": {2, nil}}))
	})
	bbCheck("both(programme(map[string]piece{\"a\": {1, []string{\"b\"}}, \"b\": {1, []string{\"a\"}}}))", "[null,[]]", func() any {
		return both(programme(map[string]piece{"a": {1, []string{"b"}}, "b": {1, []string{"a"}}}))
	})
	bbCheck("both(programme(nil))", "[0,[]]", func() any {
		return both(programme(nil))
	})
}

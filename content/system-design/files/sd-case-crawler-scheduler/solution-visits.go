// 8.9 Design a web crawler and a job scheduler
// Assignment: Plan the visits. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-visits.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

// A visit holds two values: the second and the site.
type visit [2]any

func visits(pages []string, gap int) []visit {
	left := slices.Clone(pages)
	out := []visit{}
	rested := map[string]int{}
	now := 0
	for len(left) > 0 {
		best, at := 0, max(now, rested[left[0]])
		for i, site := range left {
			// the second at which it could begin. Among equals the older page stays
			if start := max(now, rested[site]); start < at {
				best, at = i, start
			}
		}
		site := left[best]
		left = slices.Delete(left, best, best+1)
		out = append(out, visit{at, site})
		rested[site] = at + gap
		now = at + 1
	}
	return out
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
	bbCheck("visits([]string{\"a\", \"a\", \"b\"}, 5)", "[[0,\"a\"],[1,\"b\"],[5,\"a\"]]", func() any {
		return visits([]string{"a", "a", "b"}, 5)
	})
	bbCheck("visits([]string{\"a\", \"a\", \"b\", \"b\", \"c\"}, 3)", "[[0,\"a\"],[1,\"b\"],[2,\"c\"],[3,\"a\"],[4,\"b\"]]", func() any {
		return visits([]string{"a", "a", "b", "b", "c"}, 3)
	})
	bbCheck("visits([]string{\"a\", \"a\"}, 1)", "[[0,\"a\"],[1,\"a\"]]", func() any {
		return visits([]string{"a", "a"}, 1)
	})
	bbCheck("visits([]string{}, 5)", "[]", func() any {
		return visits([]string{}, 5)
	})
}

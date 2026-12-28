// 7.2 SLOs, incidents and postmortems
// Assignment: Refuse the old plan. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-plans.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

type write struct {
	plan   int
	action string
}

// both puts the two results of apply into one list, so that the tests can print them.
func both(active int, deleted []int) []any { return []any{active, deleted} }

func apply(writes []write) (active int, deleted []int) {
	deleted = []int{} // not nil, so that an empty result is printed as []
	known := map[int]bool{}
	for _, w := range writes {
		if w.action == "set" {
			known[w.plan] = true
			active = max(active, w.plan)
			continue
		}
		for plan := range known {
			if plan < w.plan && plan != active {
				delete(known, plan)
				deleted = append(deleted, plan)
			}
		}
	}
	slices.Sort(deleted)
	return active, slices.Compact(deleted)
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
	bbCheck("both(apply([]write{{1, \"set\"}, {4, \"set\"}, {2, \"set\"}, {4, \"clean\"}}))", "[4,[1,2]]", func() any {
		return both(apply([]write{{1, "set"}, {4, "set"}, {2, "set"}, {4, "clean"}}))
	})
	bbCheck("both(apply([]write{{1, \"set\"}, {3, \"clean\"}}))", "[1,[]]", func() any {
		return both(apply([]write{{1, "set"}, {3, "clean"}}))
	})
	bbCheck("both(apply([]write{{2, \"set\"}, {1, \"set\"}}))", "[2,[]]", func() any {
		return both(apply([]write{{2, "set"}, {1, "set"}}))
	})
	bbCheck("both(apply(nil))", "[0,[]]", func() any {
		return both(apply(nil))
	})
	bbCheck("both(apply([]write{{1, \"set\"}, {2, \"set\"}, {3, \"set\"}, {3, \"clean\"}, {5, \"set\"}, {5, \"clean\"}}))", "[5,[1,2,3]]", func() any {
		return both(apply([]write{{1, "set"}, {2, "set"}, {3, "set"}, {3, "clean"}, {5, "set"}, {5, "clean"}}))
	})
}

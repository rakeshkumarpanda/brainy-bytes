// 5.4 Batch and stream processing
// Assignment: Close windows with a watermark. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-windows.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"maps"
	"slices"
)

type event struct {
	source         string
	minute, amount int
}

// A window holds two numbers: the start and the sum.
type window [2]int

// both puts the two results of stream into one list, so that the tests can print them.
func both(closed []window, dropped int) []any { return []any{closed, dropped} }

func stream(events []event, size, slack int) (closed []window, dropped int) {
	const never = -1_000_000 // far below every minute
	closed = []window{}
	newest := map[string]int{}
	for _, e := range events {
		newest[e.source] = never // nothing seen yet from any source
	}
	sums, mark := map[int]int{}, never
	for _, e := range events {
		start := e.minute - e.minute%size
		if start+size <= mark {
			dropped += e.amount
		} else {
			sums[start] += e.amount
		}
		newest[e.source] = max(newest[e.source], e.minute)
		slowest := e.minute
		for _, minute := range newest {
			slowest = min(slowest, minute)
		}
		mark = max(mark, slowest-slack)
		for _, start := range slices.Sorted(maps.Keys(sums)) {
			if start+size <= mark {
				closed = append(closed, window{start, sums[start]})
				delete(sums, start)
			}
		}
	}
	return closed, dropped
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
	bbCheck("both(stream([]event{{\"A\", 1, 5}, {\"A\", 6, 1}}, 5, 0))", "[[[0,5]],0]", func() any {
		return both(stream([]event{{"A", 1, 5}, {"A", 6, 1}}, 5, 0))
	})
	bbCheck("both(stream([]event{{\"A\", 1, 5}, {\"A\", 6, 1}, {\"A\", 2, 7}}, 5, 0))", "[[[0,5]],7]", func() any {
		return both(stream([]event{{"A", 1, 5}, {"A", 6, 1}, {"A", 2, 7}}, 5, 0))
	})
	bbCheck("both(stream([]event{{\"A\", 1, 5}, {\"A\", 6, 1}, {\"A\", 2, 7}, {\"A\", 8, 1}}, 5, 3))", "[[[0,12]],0]", func() any {
		return both(stream([]event{{"A", 1, 5}, {"A", 6, 1}, {"A", 2, 7}, {"A", 8, 1}}, 5, 3))
	})
	bbCheck("both(stream([]event{{\"A\", 1, 1}, {\"A\", 20, 1}, {\"B\", 3, 1}}, 5, 0))", "[[],0]", func() any {
		return both(stream([]event{{"A", 1, 1}, {"A", 20, 1}, {"B", 3, 1}}, 5, 0))
	})
	bbCheck("both(stream([]event{{\"A\", 1, 1}, {\"B\", 2, 2}, {\"A\", 12, 3}, {\"B\", 11, 4}, {\"B\", 7, 9}}, 5, 0))", "[[[0,3]],9]", func() any {
		return both(stream([]event{{"A", 1, 1}, {"B", 2, 2}, {"A", 12, 3}, {"B", 11, 4}, {"B", 7, 9}}, 5, 0))
	})
	bbCheck("both(stream(nil, 5, 0))", "[[],0]", func() any {
		return both(stream(nil, 5, 0))
	})
}

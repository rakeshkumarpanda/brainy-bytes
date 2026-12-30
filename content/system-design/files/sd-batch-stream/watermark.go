// 5.4 Batch and stream processing
// Program "watermark" in Go, from the Brainy Bytes System Design subject.
// Run it with go run watermark.go.

package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
)

type event struct {
	source         string
	minute, rupees int
}

var events = []event{
	{"A", 1, 5}, {"B", 2, 1}, {"A", 4, 2}, {"A", 7, 3}, {"B", 6, 4}, {"A", 12, 1},
	{"B", 3, 8}, {"B", 11, 2}, {"A", 9, 6}, {"B", 16, 1}, {"A", 17, 1},
}

const size = 5

// run closes windows. slack says how far a source may be out of order, and allowed how long a closed window can still be corrected.
func run(slack, allowed int) (out []string, dropped int) {
	seen := map[string]int{"A": 0, "B": 0}
	open, closed := map[int]int{}, map[int]bool{}
	mark := 0
	for _, e := range events {
		start := e.minute - e.minute%size
		if start+size+allowed <= mark {
			dropped += e.rupees // nobody waits for this window any more
		} else {
			open[start] += e.rupees
			if closed[start] {
				out = append(out, fmt.Sprintf("%d: corrected to %d", start, open[start]))
			}
		}
		seen[e.source] = max(seen[e.source], e.minute)
		mark = max(mark, min(seen["A"], seen["B"])-slack) // the slowest source decides
		for _, s := range slices.Sorted(maps.Keys(open)) {
			if s+size <= mark && !closed[s] {
				closed[s] = true
				out = append(out, fmt.Sprintf("%d: %d", s, open[s]))
			}
		}
	}
	return out, dropped
}

func main() {
	for _, rule := range [][2]int{{0, 0}, {4, 0}, {0, 5}} {
		out, dropped := run(rule[0], rule[1])
		fmt.Printf("slack %d, allowed lateness %d: %s | dropped %d\n", rule[0], rule[1], strings.Join(out, ", "), dropped)
	}
}

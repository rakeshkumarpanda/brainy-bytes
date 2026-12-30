// 1.2 Networking that changes designs
// Program "calls" in Go, from the Brainy Bytes System Design subject.
// Run it with go run calls.go.

// A checkout page makes six calls. Each needs some milliseconds and the results of other calls.
package main

import "fmt"

type call struct {
	name  string
	ms    int
	needs []string // the calls that must be ready first
}

func main() {
	calls := []call{
		{"user", 20, nil},
		{"cart", 30, []string{"user"}},
		{"stock", 40, []string{"cart"}},
		{"prices", 25, []string{"cart"}},
		{"tax", 15, []string{"prices"}},
		{"recommend", 60, []string{"user"}},
	}

	done := map[string]int{}
	inARow, last := 0, 0
	for _, c := range calls {
		start := 0
		for _, need := range c.needs {
			if done[need] > start { // wait for the slowest thing it needs
				start = done[need]
			}
		}
		ready := start + c.ms
		done[c.name] = ready
		fmt.Printf("%-10s starts at %3d ms, ready at %3d ms\n", c.name, start, ready)
		inARow += c.ms
		if ready > last {
			last = ready
		}
	}
	fmt.Printf("one after another %d ms, as early as possible %d ms\n", inARow, last)
}

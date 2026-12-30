//@note A Go map has no order, so the requests stand in a slice, and their places in that slice are their names inside the plans.

// Six requests, a machine with three places. Each request needs as many steps as its answer has words.
package main

import (
	"fmt"
	"strings"
)

var (
	names = []string{"a", "b", "c", "d", "e", "f"}
	need  = []int{2, 9, 3, 2, 4, 2}
)

const places = 3

// wholeGroups starts a new group when everybody in the old one is ready.
func wholeGroups() (ready []int, now int) {
	ready = make([]int, len(need))
	for i := 0; i < len(need); i += places {
		longest := 0
		for n := i; n < min(i+places, len(need)); n++ {
			ready[n] = now + need[n]
			longest = max(longest, need[n])
		}
		now += longest
	}
	return ready, now
}

// stepByStep gives the free places away again after each step.
func stepByStep() (ready []int, now int) {
	ready = make([]int, len(need))
	next := 0             // the first request that still stands in the line
	busy := map[int]int{} // request -> steps that it still needs
	for next < len(need) || len(busy) > 0 {
		for next < len(need) && len(busy) < places {
			busy[next] = need[next]
			next++
		}
		now++
		for n := range busy {
			busy[n]--
			if busy[n] == 0 {
				ready[n] = now
				//@ Deleting from a map while a loop runs over it is allowed in Go.
				delete(busy, n)
			}
		}
	}
	return ready, now
}

func sum(numbers []int) (total int) {
	for _, n := range numbers {
		total += n
	}
	return total
}

func show(name string, ready []int, steps int) {
	var parts []string
	for n, step := range ready {
		parts = append(parts, fmt.Sprintf("%s: %d", names[n], step))
	}
	fmt.Println(name, "{"+strings.Join(parts, ", ")+"}")
	inUse := 100 * float64(sum(need)) / float64(steps*places)
	fmt.Printf("  steps: %d  places in use: %.0f percent  average wait: %.1f\n", steps, inUse, float64(sum(ready))/6)
}

func main() {
	ready, steps := wholeGroups()
	show("whole_groups", ready, steps)
	ready, steps = stepByStep()
	show("step_by_step", ready, steps)
}

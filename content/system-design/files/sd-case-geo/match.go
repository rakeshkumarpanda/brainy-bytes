// 8.5 Design nearby search and ride hailing
// Program "match" in Go, from the Brainy Bytes System Design subject.
// Run it with go run match.go.

// Three riders, three drivers, and the minutes each driver would need. Greedy against the best plan.
package main

import (
	"fmt"
	"slices"
	"strings"
)

var minutes = [][]int{ // to drivers 0, 1 and 2
	{2, 3, 9},  // Asha
	{1, 8, 12}, // Bela
	{4, 5, 6},  // Chen
}

func sum(list []int) int {
	total := 0
	for _, n := range list {
		total += n
	}
	return total
}

func show(list []int) string { return strings.ReplaceAll(fmt.Sprint(list), " ", ", ") }

// plans gives every way to hand the free drivers to the riders from number rider on, as lists of minutes.
func plans(rider int, free []int) [][]int {
	if rider == len(minutes) {
		return [][]int{{}}
	}
	var all [][]int
	for i, driver := range free {
		others := slices.Concat(free[:i], free[i+1:])
		for _, rest := range plans(rider+1, others) {
			all = append(all, append([]int{minutes[rider][driver]}, rest...))
		}
	}
	return all
}

func main() {
	free, greedy := []int{0, 1, 2}, []int{}
	for _, row := range minutes { // each request is served at once
		best := slices.MinFunc(free, func(a, b int) int { return row[a] - row[b] })
		free = slices.DeleteFunc(free, func(driver int) bool { return driver == best })
		greedy = append(greedy, row[best])
	}
	fmt.Println("one after the other:", show(greedy), "sum", sum(greedy), "longest", slices.Max(greedy))

	all := plans(0, []int{0, 1, 2})
	best := slices.MinFunc(all, func(a, b []int) int { return sum(a) - sum(b) }) // look at all together
	fmt.Println("all together:       ", show(best), "sum", sum(best), "longest", slices.Max(best))
	fmt.Println("plans compared:", len(all))
}

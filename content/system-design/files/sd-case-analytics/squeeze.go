// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "squeeze" in Go, from the Brainy Bytes System Design subject.
// Run it with go run squeeze.go.

// Sixty measurements of one server, one for each second. We keep one line for the minute. What survives?
package main

import (
	"fmt"
	"math"
	"slices"
)

func repeat(value, times int) []int { return slices.Repeat([]int{value}, times) }

func avg(v []int) float64 {
	sum := 0
	for _, x := range v {
		sum += x
	}
	return float64(sum) / float64(len(v))
}

func p99(v []int) int {
	sorted := slices.Clone(v)
	slices.Sort(sorted)
	return sorted[int(math.Ceil(float64(len(v))*0.99))-1]
}

var edges = []int{10, 25, 50, 100, 250, 500, 1000, 2500}

// boxes counts how many are at most 10, at most 25, ...
func boxes(v []int) []int {
	counts := make([]int, len(edges))
	for i, edge := range edges {
		for _, x := range v {
			if x <= edge {
				counts[i]++
			}
		}
	}
	return counts
}

func main() {
	times := append(repeat(20, 57), 900, 950, 980) // milliseconds: three seconds of this minute were terrible
	fmt.Printf("average: %.1f  largest: %d\n", avg(times), slices.Max(times))

	// Two servers with different load. The average of the averages is wrong, and so is the average of percentiles.
	busy, quiet := slices.Concat(repeat(100, 900), repeat(300, 100)), append(repeat(10, 9), 2000)
	all := slices.Concat(busy, quiet)
	fmt.Printf("average of two averages: %.1f   true average: %.1f\n", (avg(busy)+avg(quiet))/2, avg(all))
	fmt.Printf("average of two p99:      %.1f   true p99: %d\n", float64(p99(busy)+p99(quiet))/2, p99(all))

	// Counts in fixed boxes can be added, for any number of servers and minutes.
	both := boxes(busy)
	for i, n := range boxes(quiet) {
		both[i] += n
	}
	need := int(math.Ceil(float64(both[len(both)-1]) * 0.99))
	box := slices.IndexFunc(both, func(n int) bool { return n >= need })
	fmt.Println("p99 from added boxes: at most", edges[box], "ms")
}

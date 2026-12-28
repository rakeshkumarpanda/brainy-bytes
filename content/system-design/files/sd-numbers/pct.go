// 1.3 Latency numbers, percentiles and estimation
// Program "pct" in Go, from the Brainy Bytes System Design subject.
// Run it with go run pct.go.

// Twenty response times in ms from one minute of a service. Compare the mean with the percentiles.
package main

import (
	"fmt"
	"math"
	"slices"
)

func percentile(values []int, p int) int {
	// nearest rank: the smallest value that at least p percent of the values are at or below
	ordered := slices.Clone(values)
	slices.Sort(ordered)
	rank := int(math.Ceil(float64(p*len(ordered)) / 100))
	if rank < 1 {
		rank = 1
	}
	return ordered[rank-1]
}

func main() {
	times := []int{12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}

	sum := 0
	for _, t := range times {
		sum += t
	}
	fmt.Printf("mean %.1f ms\n", float64(sum)/float64(len(times)))
	for _, p := range []int{50, 90, 95, 99} {
		fmt.Printf("p%-3d %d ms\n", p, percentile(times, p))
	}
	fmt.Println("2 of 20 requests were slow, and the mean hides them: it is neither typical nor worst")
}

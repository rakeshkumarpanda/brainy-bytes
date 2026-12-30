// 7.1 Observability: seeing inside a running system
// Program "hist" in Go, from the Brainy Bytes System Design subject.
// Run it with go run hist.go.

// Three servers report how long their requests took. What is the p99 of all of them together?
package main

import (
	"fmt"
	"math"
	"slices"
	"strings"
)

// p gives the value that q percent of the requests do not exceed.
func p(values []int, q float64) int {
	sorted := slices.Clone(values)
	slices.Sort(sorted)
	return sorted[int(math.Ceil(q/100*float64(len(sorted))))-1]
}

// server makes n quick requests and some slow ones.
func server(n, quick, slowOnes, slow int) []int {
	values := make([]int, n+slowOnes)
	for i := range values {
		values[i] = quick
		if i >= n {
			values[i] = slow
		}
	}
	return values
}

var bounds = []int{25, 50, 100, 500, 1000} // each server only counts how many requests were at most this slow

func count(values []int) []int {
	counts := make([]int, len(bounds))
	for i, bound := range bounds {
		for _, value := range values {
			if value <= bound {
				counts[i]++
			}
		}
	}
	return counts
}

func main() {
	busy := server(980, 20, 20, 900) // 1,000 requests, 2 percent are very slow
	calm := server(99, 15, 1, 40)    // 100 requests
	idle := server(99, 15, 1, 30)    // 100 requests

	each := []int{p(busy, 99), p(calm, 99), p(idle, 99)}
	fmt.Printf("p99 of each server : [%d, %d, %d]\n", each[0], each[1], each[2])
	fmt.Println("average of the p99s:", (each[0]+each[1]+each[2])/3)
	fmt.Println("p99 of all requests:", p(slices.Concat(busy, calm, idle), 99))

	total := make([]int, len(bounds))
	for _, values := range [][]int{busy, calm, idle} {
		for i, n := range count(values) {
			total[i] += n
		}
	}
	var buckets []string
	for i, bound := range bounds {
		buckets = append(buckets, fmt.Sprintf("%d: %d", bound, total[i]))
	}
	fmt.Printf("buckets added up   : {%s}\n", strings.Join(buckets, ", "))

	rank := 0.99 * float64(total[len(total)-1])
	i := slices.IndexFunc(total, func(n int) bool { return float64(n) >= rank })
	below, low := float64(total[i-1]), float64(bounds[i-1])
	guess := low + (float64(bounds[i])-low)*(rank-below)/(float64(total[i])-below)
	fmt.Printf("p99 from buckets   : between %.0f and %d ms, estimated %.0f\n", low, bounds[i], guess)
}

// 7.7 Compute, autoscaling and cost
// Program "promise" in Go, from the Brainy Bytes System Design subject.
// Run it with go run promise.go.

// How many machines should we promise to pay for during a whole year?
// m7i.large, Linux, N. Virginia, read on 25 December 2026: price per hour without and with a promise of one year.
package main

import "fmt"

const full, promised = 0.1008, 0.06668

var need = []int{4, 3, 3, 5, 8, 10, 12, 12, 11, 9, 7, 5} // machines in use, for each two hours of a day

func day(promise int) float64 {
	extra := 0
	for _, n := range need {
		extra += max(0, n-promise) // rented when needed
	}
	return 2 * (12*float64(promise)*promised + float64(extra)*full)
}

func main() {
	fmt.Printf("a promised machine must work more than %.0f%% of the time\n", 100*promised/full)
	best := 0
	for k := range 13 {
		if day(k) < day(best) {
			best = k
		}
	}
	for _, k := range []int{0, 3, 5, 7, 9, 12} {
		busy := 0
		for _, n := range need {
			if n >= k {
				busy++
			}
		}
		share := 100 * float64(busy) / 12
		fmt.Printf("promise %2d: %6.2f per day, machine number %d works %.0f%% of the time\n", k, day(k), k, share)
	}
	fmt.Printf("best: %d machines, %.0f%% saved\n", best, 100*(1-day(best)/day(0)))
}

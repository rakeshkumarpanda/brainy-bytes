// 5.2 Idempotency, the outbox, CDC and exactly once
// Program "threeways" in Go, from the Brainy Bytes System Design subject.
// Run it with go run threeways.go.

package main

import (
	"fmt"
	"math/rand/v2"
)

const (
	saveFirst   = "save the place first"
	workFirst   = "work first"
	rememberIDs = "work first, remember ids"
)

// run handles events that are worth 10 rupees each. The worker may crash between its two steps.
func run(way string, events int, crash float64, seed uint64) (deliveries, total int) {
	random := rand.New(rand.NewPCG(seed, seed))
	seen := map[int]bool{}
	for event := range events {
		for { // until the place behind this event is saved
			deliveries++
			crashed := random.Float64() < crash
			if way == saveFirst {
				if !crashed {
					total += 10
				}
				break // the place is saved, whatever happened to the work
			}
			if way == workFirst || !seen[event] {
				total += 10
				seen[event] = true // in one transaction with the work
			}
			if !crashed {
				break
			}
		}
	}
	return deliveries, total
}

func main() {
	for _, way := range []string{saveFirst, workFirst, rememberIDs} {
		deliveries, total := run(way, 1000, 0.05, 10)
		fmt.Printf("%-25s %d deliveries  %6d rupees  off by %+d\n", way, deliveries, total, total-10_000)
	}
}

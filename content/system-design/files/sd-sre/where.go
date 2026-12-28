// 7.2 SLOs, incidents and postmortems
// Program "where" in Go, from the Brainy Bytes System Design subject.
// Run it with go run where.go.

// One minute of a shop, seen from two places. The app server crashed for a part of it.
package main

import (
	"fmt"
	"slices"
)

func share(good, total int) string {
	return fmt.Sprintf("%.2f percent of %d", 100*float64(good)/float64(total), total)
}

func isUp(r string) bool {
	return r != "error" && r != "refused"
}

func isOK(r string) bool {
	return r == "ok"
}

// count says how many of the requests are good.
func count(requests []string, good func(string) bool) int {
	n := 0
	for _, r := range requests {
		if good(r) {
			n++
		}
	}
	return n
}

func main() {
	requests := slices.Concat(
		slices.Repeat([]string{"ok"}, 940),
		slices.Repeat([]string{"slow"}, 20),
		slices.Repeat([]string{"error"}, 10),
		slices.Repeat([]string{"refused"}, 30), // refused: nobody was there to answer
	)

	var seenByApp []string // a dead program writes no log
	for _, r := range requests {
		if r != "refused" {
			seenByApp = append(seenByApp, r)
		}
	}
	seenByBalancer := requests // it saw everybody who came to the door

	fmt.Println("availability, app log      :", share(count(seenByApp, isUp), len(seenByApp)))
	fmt.Println("availability, load balancer:", share(count(seenByBalancer, isUp), len(seenByBalancer)))
	fmt.Println("good means answered AND quick:", share(count(requests, isOK), len(requests)))
}

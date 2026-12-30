// 8.4 Collaborative editing and offline sync
// Program "estimate" in Go, from the Brainy Bytes System Design subject.
// Run it with go run estimate.go.

// Editing together in numbers: whole documents against small changes.
package main

import "fmt"

const (
	openDocs = 2_000_000   // open in the busy hour
	people   = 3_000_000   // looking at them, 1.5 for each document
	typing   = people / 10 // really typing in this moment
	bundles  = 2           // each of them sends 2 bundles of keystrokes per second
	doc      = 100_000     // bytes
	change   = 100
)

// thousands writes 600000 as 600,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	changes := typing * bundles
	fmt.Printf("changes            %10s per second\n", thousands(changes))
	fmt.Printf("as whole documents %10s GB per second\n", thousands(changes*doc/1_000_000_000))
	fmt.Printf("as small changes   %10s MB per second, %s times less\n", thousands(changes*change/1_000_000), thousands(doc/change))
	fmt.Printf("document servers   %10s if one takes care of 20,000 open documents\n", thousands(openDocs/20_000))
	day := float64(changes) / 5 * change * 86_400
	fmt.Printf("history            %10.1f TB per day, with an average of a fifth of the busy hour\n", day/1e12)
}

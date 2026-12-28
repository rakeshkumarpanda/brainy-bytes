// 8.6 Design ticket booking and flash sales
// Program "room" in Go, from the Brainy Bytes System Design subject.
// Run it with go run room.go.

// A waiting room: two million people come at the opening, and the shop can serve only some of them at a time.
package main

import (
	"fmt"
	"math"
)

const (
	visit   = 180.0 // seconds that a visitor stays in the shop
	people  = 2_000_000
	tickets = 60_000
	basket  = 2.5
	share   = 0.6 // 60 percent of those who enter really buy
)

// thousands writes a number with commas between the groups of three digits.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	buyers := tickets / basket
	letIn := int(math.Round(buyers / share))     // so many must enter until the tickets are gone
	for _, inside := range []int{3_000, 9_000} { // how many visitors the shop can serve at the same time
		perSecond := float64(inside) / visit // Little's law: people inside = arrivals per second x time inside
		fmt.Printf("%s inside: %.1f enter each second, sold out after %.0f minutes\n", thousands(inside), perSecond, float64(letIn)/perSecond/60)
	}
	fmt.Printf("number %s in the line is about the last one with a chance\n", thousands(letIn))
	fmt.Printf("%s people wait for nothing, so tell them early\n", thousands(people-letIn))
}

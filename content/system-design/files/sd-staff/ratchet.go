// 8.15 Staff level design
// Program "ratchet" in Go, from the Brainy Bytes System Design subject.
// Run it with go run ratchet.go.

// A ratchet turns in one direction only. The number of old calls may fall and may never rise again.
package main

import (
	"fmt"
	"maps"
	"slices"
)

var allowed = map[string]int{"shop": 14, "search": 6, "billing": 9}

func check(counted map[string]int) bool {
	ok := true
	for _, team := range slices.Sorted(maps.Keys(counted)) {
		now, limit := counted[team], allowed[team] // the limit of an unknown team is 0
		if now > limit {
			ok = false
			fmt.Printf("  %s: %d old calls, allowed are %d. Use the new login instead.\n", team, now, limit)
		} else if now < limit {
			allowed[team] = now
			fmt.Printf("  %s: %d down to %d, and that is the new limit\n", team, limit, now)
		}
	}
	return ok
}

func main() {
	changes := []struct {
		what    string
		counted map[string]int
	}{
		{"shop moves five pages", map[string]int{"shop": 9, "search": 6, "billing": 9}},
		{"search copies an old example", map[string]int{"shop": 9, "search": 7, "billing": 9}},
		{"a new team starts with the old way", map[string]int{"shop": 9, "search": 6, "billing": 9, "coupons": 1}},
		{"billing is finished", map[string]int{"shop": 9, "search": 6, "billing": 0}},
		{"shop goes back a little", map[string]int{"shop": 11, "search": 6, "billing": 0}},
	}
	for _, change := range changes {
		fmt.Println(change.what)
		if check(change.counted) {
			fmt.Println("  merged")
		} else {
			fmt.Println("  stopped")
		}
	}
	left := 0
	for _, n := range allowed {
		left += n
	}
	fmt.Println("left:", left, "of 29")
}

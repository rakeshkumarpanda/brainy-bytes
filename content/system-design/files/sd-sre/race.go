// 7.2 SLOs, incidents and postmortems
// Program "race" in Go, from the Brainy Bytes System Design subject.
// Run it with go run race.go.

// Two workers bring address plans to DNS, and one of them is slow. A model of the fault, not the real program.
package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
)

func run(checkWhenWriting bool) {
	plans := map[int][]string{}
	for n := 1; n <= 4; n++ { // plan 4 is the newest
		plans[n] = []string{fmt.Sprintf("10.0.%d.1", n), fmt.Sprintf("10.0.%d.2", n)}
	}
	active := 1 // plan 1 is in use

	// The slow worker takes plan 2. It checks once that this is newer than the active one, and is held up.
	slow := 2
	allowed := slow > active
	fmt.Println("slow worker : plan 2 is newer than plan", active, "->", allowed)

	active = 4 // the quick worker brings the newest plan
	fmt.Println("quick worker: plan 4 is active")

	// The slow worker goes on. Its permission is old by now.
	if checkWhenWriting {
		allowed = slow > active // look again in the same step as the write
	}
	if allowed {
		active = slow
		fmt.Println("slow worker : writes plan 2 -> active plan", active)
	} else {
		fmt.Println("slow worker : plan 2 is refused -> active plan", active)
	}

	for n := range plans { // the quick worker tidies up old plans
		if n >= 4-1 || checkWhenWriting && n == active {
			continue
		}
		delete(plans, n) // Go allows this while the loop runs
	}
	left := slices.Sorted(maps.Keys(plans))
	fmt.Printf("clean up    : plans left [%d, %d]\n", left[0], left[1])
	if addresses, ok := plans[active]; ok {
		fmt.Printf("DNS answers : [%s]\n", strings.Join(addresses, ", "))
	} else {
		fmt.Println("DNS answers : nothing, the record is empty")
	}
}

func main() {
	fmt.Println("checked only at the start")
	run(false)
	fmt.Println("checked in the moment of writing")
	run(true)
}

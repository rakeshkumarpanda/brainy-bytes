// 8.15 Staff level design
// Program "plan" in Go, from the Brainy Bytes System Design subject.
// Run it with go run plan.go.

// Which work decides when the programme ends? Weeks and dependencies of the example.
package main

import (
	"fmt"
	"slices"
	"strings"
)

type piece struct {
	name  string
	weeks int
	needs []string
}

func plan(work []piece) (weeks int, path []string) {
	end, before := map[string]int{}, map[string]string{}
	latest := ""             // the piece that ends last
	for _, p := range work { // the list is written so that needs come first
		last := ""
		for _, need := range p.needs {
			if end[need] > end[last] {
				last = need
			}
		}
		before[p.name] = last
		end[p.name] = end[last] + p.weeks // without a last piece this is 0 + weeks
		if end[p.name] > end[latest] {
			latest = p.name
		}
	}
	for name := latest; name != ""; name = before[name] {
		path = append(path, name)
	}
	slices.Reverse(path)
	return end[latest], path
}

func main() {
	work := []piece{
		{"agree on the design", 3, nil},
		{"build the new login", 8, []string{"agree on the design"}},
		{"write the tool", 5, []string{"agree on the design"}},
		{"pilot with payments", 4, []string{"build the new login"}},
		{"move seven easy teams", 6, []string{"write the tool", "pilot with payments"}},
		{"move the old app", 9, []string{"pilot with payments"}},
		{"switch off", 2, []string{"move seven easy teams", "move the old app"}},
	}
	weeks, path := plan(work)
	fmt.Println(weeks, "weeks:", strings.Join(path, " > "))
	for i, p := range work {
		changed := slices.Clone(work)
		changed[i].weeks += 3
		later, _ := plan(changed)
		fmt.Printf("three weeks late: %-22s the end moves by %d\n", p.name, later-weeks)
	}
}

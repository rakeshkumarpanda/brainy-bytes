// 6.8 Monolith to microservices and back
// Program "lockstep" in Go, from the Brainy Bytes System Design subject.
// Run it with go run lockstep.go.

// Who has to be released together? The history of releases knows it better than any drawing.
package main

import (
	"fmt"
	"maps"
	"slices"
)

var releases = [][]string{ // the services that went out on the same day for the same wish
	{"orders", "customers", "mail"}, {"orders", "customers"}, {"catalogue"}, {"orders", "customers", "stock"},
	{"catalogue"}, {"stock"}, {"orders", "customers"}, {"catalogue"}, {"mail"}, {"orders", "customers"},
}

type pair struct{ a, b string }

func main() {
	alone, times, together := map[string]int{}, map[string]int{}, map[pair]int{}
	var pairs []pair // each pair once, in the order in which they appear
	for _, release := range releases {
		for _, s := range release {
			times[s]++
			if len(release) == 1 {
				alone[s]++
			}
		}
		names := slices.Clone(release)
		slices.Sort(names)
		for i, a := range names {
			for _, b := range names[i+1:] {
				p := pair{a, b}
				if together[p] == 0 {
					pairs = append(pairs, p)
				}
				together[p]++
			}
		}
	}

	for _, s := range slices.Sorted(maps.Keys(times)) {
		fmt.Printf("%-10s released %d times, alone %d times\n", s, times[s], alone[s])
	}
	slices.SortStableFunc(pairs, func(x, y pair) int { return together[y] - together[x] })
	for _, p := range pairs[:3] {
		n := together[p]
		share := float64(n) / float64(times[p.a]+times[p.b]-n)
		fmt.Printf("%s + %s: together %d times, %.0f%% of all releases of either\n", p.a, p.b, n, 100*share)
	}
}

// 7.7 Compute, autoscaling and cost
// Program "unit" in Go, from the Brainy Bytes System Design subject.
// Run it with go run unit.go.

// From a pile of bills to one number that means something: the cost of one order.
package main

import "fmt"

type line struct {
	team    string // the tag, empty if somebody forgot it
	kind    string
	dollars int // in this month
}

func main() {
	bill := []line{
		{"orders", "server", 5200}, {"orders", "database", 3900}, {"search", "server", 2600},
		{"photos", "traffic", 3100}, {"shared", "network", 1500}, {"", "server", 1700},
	}
	total, direct := 0, map[string]int{}
	for _, l := range bill {
		total += l.dollars
		direct[l.team] += l.dollars
	}
	months := []struct {
		name            string
		dollars, orders int
	}{{"May", 16_000, 400_000}, {"June", total, 520_000}}
	for _, m := range months {
		cents := 100 * float64(m.dollars) / float64(m.orders)
		fmt.Printf("%s: %d dollars, %d orders, %.2f cents per order\n", m.name, m.dollars, m.orders, cents)
	}

	fmt.Printf("without a tag: %.0f%% of the bill\n", 100*float64(direct[""])/float64(total))
	teams, base := []string{"orders", "search", "photos"}, 0
	for _, team := range teams {
		base += direct[team]
	}
	for _, team := range teams {
		dollars := float64(direct[team])
		part := float64(direct["shared"]) * dollars / float64(base) // shared costs follow the direct ones
		fmt.Printf("%s: %.0f + %.0f shared = %.0f\n", team, dollars, part, dollars+part)
	}
}

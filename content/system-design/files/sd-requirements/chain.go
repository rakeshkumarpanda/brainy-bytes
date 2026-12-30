// 1.4 Requirements, availability and scalability
// Program "chain" in Go, from the Brainy Bytes System Design subject.
// Run it with go run chain.go.

// Availability of parts in a row, of copies side by side, and of copies that share a cause of failure.
package main

import (
	"fmt"
	"math"
)

const hours = 365 * 24

func inARow(parts ...float64) float64 {
	total := 1.0
	for _, a := range parts {
		total *= a // every part must be up
	}
	return total
}

func copies(a, n float64) float64 {
	return 1 - math.Pow(1-a, n) // down only when all n are down
}

func copiesWithSharedCause(a, n, shared float64) float64 {
	down := 1 - a
	common := down * shared // this share of the failures hits all copies together
	alone := down - common
	return 1 - (common + math.Pow(alone, n))
}

func show(name string, a float64) {
	fmt.Printf("%-34s %.4f%%   down %6.2f hours a year\n", name, a*100, (1-a)*hours)
}

func main() {
	one := 0.999
	pair := copies(one, 2)
	show("one part", one)
	show("three parts in a row", inARow(one, one, one))
	show("three parts, two copies of each", inARow(pair, pair, pair))
	show("one part, two copies", pair)
	show("two copies, 10% shared failures", copiesWithSharedCause(one, 2, 0.10))
}

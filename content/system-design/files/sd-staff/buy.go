// 8.15 Staff level design
// Program "buy" in Go, from the Brainy Bytes System Design subject.
// Run it with go run buy.go.

// Build or buy, as money over time. All inputs are assumptions of the example. Change them, that is what the program is for.
package main

import (
	"fmt"
	"math"
	"strconv"
)

const personMonth = 9_000 // euros for one engineer and month, with everything around it

// build needs people for the first months, then a part of a person for ever.
func build(months, people, first int, care float64) []int {
	sums := make([]int, months)
	for i := range sums {
		m := i + 1
		sums[i] = int(math.Round(personMonth * (float64(people*min(m, first)) + care*float64(max(0, m-first)))))
	}
	return sums
}

// buy needs somebody who connects it, then a fee that grows with our use.
func buy(months int, fee, growth, connect float64) []int {
	total := personMonth * connect
	sums := make([]int, months)
	for m := range sums {
		total += fee * math.Pow(1+growth, float64(m/12))
		sums[m] = int(math.Round(total))
	}
	return sums
}

// crossing returns the first month in which building is cheaper in total.
func crossing(a, b []int) string {
	for m := range a {
		if a[m] < b[m] {
			return strconv.Itoa(m + 1)
		}
	}
	return "none"
}

// money puts a comma after each group of three digits.
func money(n int) string {
	text := strconv.Itoa(n)
	for i := len(text) - 3; i > 0; i -= 3 {
		text = text[:i] + "," + text[i:]
	}
	return text
}

func main() {
	made := build(60, 3, 6, 0.5)
	for _, growth := range []float64{0, 0.5, 1} {
		bought := buy(60, 4_000, growth, 1)
		fmt.Printf("fee grows %3.0f%% a year: after 5 years built %9s  bought %9s  building wins from month %s\n",
			100*growth, money(made[59]), money(bought[59]), crossing(made, bought))
	}

	late := build(60, 3, 9, 1)
	bought := buy(60, 4_000, 0.5, 1)
	fmt.Printf("built late and with a full person of care: %s, building wins from month %s\n", money(late[59]), crossing(late, bought))
}

// @note Go has no ready function for all orders of a list. The function permutations builds them: it puts each step first once and adds all orders of the rest.
// Two buyers, each with two steps: read the number of seats, then write the number minus one.
// We try every possible order of the four steps and look at what is left of 10 seats.
package main

import (
	"fmt"
	"slices"
	"strings"
)

func permutations(steps []string) [][]string {
	if len(steps) == 0 {
		return [][]string{{}}
	}
	var all [][]string
	for i, first := range steps {
		rest := append(slices.Clone(steps[:i]), steps[i+1:]...)
		for _, tail := range permutations(rest) {
			all = append(all, append([]string{first}, tail...))
		}
	}
	return all
}

func main() {
	good, bad := 0, 0
	for _, order := range permutations([]string{"A reads", "A writes", "B reads", "B writes"}) {
		if slices.Index(order, "A reads") > slices.Index(order, "A writes") ||
			slices.Index(order, "B reads") > slices.Index(order, "B writes") {
			continue // a buyer always reads before writing
		}
		seats := 10
		seen := map[string]int{}
		for _, step := range order {
			who, what, _ := strings.Cut(step, " ")
			if what == "reads" {
				seen[who] = seats
			} else {
				seats = seen[who] - 1
			}
		}
		verdict := ""
		if seats == 8 {
			good++
		} else {
			bad++
			verdict = "(wrong)"
		}
		fmt.Println(strings.Join(order, ", "), "->", seats, "left", verdict)
	}
	fmt.Println("right:", good, " wrong:", bad)
}

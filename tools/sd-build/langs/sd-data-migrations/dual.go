//@note Python makes all orders of the four steps with itertools.permutations and throws out the impossible ones. Here a small function calls itself and builds only the possible ones: the next step is always the next one of A or the next one of B.
// Two customers change the same price. The program writes to the old store and then to the new one.
package main

import (
	"fmt"
	"slices"
	"strings"
)

type step struct{ who, where string }

func play(order []step) map[string]string {
	store := map[string]string{"old": "nil", "new": "nil"}
	for _, s := range order {
		store[s.where] = s.who
	}
	return store
}

// mix returns all ways to mix the steps of two customers. Each of them keeps his own order.
func mix(begun, a, b []step) [][]step {
	if len(a) == 0 && len(b) == 0 {
		return [][]step{begun}
	}
	var all [][]step
	if len(a) > 0 {
		all = append(all, mix(append(slices.Clone(begun), a[0]), a[1:], b)...)
	}
	if len(b) > 0 {
		all = append(all, mix(append(slices.Clone(begun), b[0]), a, b[1:])...)
	}
	return all
}

func main() {
	orders := mix(nil, []step{{"A", "old"}, {"A", "new"}}, []step{{"B", "old"}, {"B", "new"}})
	apart := 0
	for _, order := range orders {
		var steps []string
		for _, s := range order {
			steps = append(steps, s.who+" "+s.where)
		}
		end, remark := play(order), ""
		if end["old"] != end["new"] {
			apart++
			remark = "  DIFFERENT"
		}
		fmt.Printf("%s -> old %s, new %s %s\n", strings.Join(steps, ", "), end["old"], end["new"], remark)
	}
	fmt.Printf("%d of %d orders end apart, and nobody got an error\n", apart, len(orders))

	crash := play([]step{{"A", "old"}}) // the program dies between its two writes
	fmt.Printf("crash after the first write: {old: %s, new: %s}\n", crash["old"], crash["new"])

	log := []string{"A", "B"} // the old store writes its diary in its own order
	copied := ""
	for _, who := range log {
		copied = who
	}
	fmt.Printf("copied from the diary: old %s, new %s\n", log[len(log)-1], copied)
}

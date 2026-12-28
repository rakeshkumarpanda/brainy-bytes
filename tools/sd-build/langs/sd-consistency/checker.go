// Is this history linearizable? Try every order that respects real time.
package main

import (
	"fmt"
	"slices"
	"strings"
)

type op struct {
	who, kind         string
	value, start, end int
}

// explain returns one good order of the operations, and false if there is none.
func explain(todo []op, value int, order []op) ([]op, bool) {
	if len(todo) == 0 {
		return order, true
	}
	firstEnd := todo[0].end
	for _, o := range todo {
		firstEnd = min(firstEnd, o.end)
	}
	for i, o := range todo {
		if o.start > firstEnd { // another one was over before this one began
			continue
		}
		if o.kind == "read" && o.value != value { // a read must return the current value
			continue
		}
		//@ Concat makes a new slice. With append on todo itself the other branches of the search would see changed data.
		rest := slices.Concat(todo[:i], todo[i+1:])
		//@ After a write the current value is the written one. A read has returned the current value, so nothing changes.
		if found, ok := explain(rest, o.value, slices.Concat(order, []op{o})); ok {
			return found, true
		}
	}
	return nil, false
}

func main() {
	stories := []struct {
		name    string
		history []op
	}{
		{"one", []op{{"Asha", "write", 1, 0, 6}, {"Bilal", "read", 1, 2, 4}, {"Chen", "read", 1, 5, 8}}},
		{"two", []op{{"Asha", "write", 1, 0, 6}, {"Bilal", "read", 0, 1, 5}, {"Chen", "read", 1, 2, 4}}},
		{"three", []op{{"Asha", "write", 1, 0, 9}, {"Bilal", "read", 1, 2, 4}, {"Chen", "read", 0, 5, 8}}},
	}
	for _, s := range stories {
		order, ok := explain(s.history, 0, nil)
		if !ok {
			fmt.Println(s.name + ": NOT linearizable")
			continue
		}
		var told []string
		for _, o := range order {
			told = append(told, fmt.Sprintf("%s %ss %d", o.who, o.kind, o.value))
		}
		fmt.Printf("%s: ok, %s\n", s.name, strings.Join(told, ", "))
	}
}

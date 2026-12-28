// 4.2 Time, order and unique ids
// Program "lamport" in Go, from the Brainy Bytes System Design subject.
// Run it with go run lamport.go.

// Lamport clocks. Nobody looks at the wall. Everybody only counts.
package main

import (
	"fmt"
	"slices"
	"strings"
)

type Step struct {
	who, what, letter string
}

type Seen struct {
	number    int
	who, what string
}

func main() {
	story := []Step{
		{"Asha", "writes the list", ""},
		{"Chen", "makes tea", ""},
		{"Asha", "sends the list", "list"},
		{"Bilal", "gets the list", "list"},
		{"Bilal", "goes shopping", ""},
		{"Chen", "washes the cups", ""},
		{"Bilal", "sends the bill", "bill"},
		{"Chen", "gets the bill", "bill"},
	}
	clock := map[string]int{}
	onTheWay := map[string]int{} // a letter that is not there gives 0
	var seen []Seen
	for _, step := range story {
		// receive: jump past the number on the letter
		clock[step.who] = max(clock[step.who], onTheWay[step.letter])
		clock[step.who]++ // every event counts one up
		if strings.HasPrefix(step.what, "sends") {
			onTheWay[step.letter] = clock[step.who] // the letter carries the number
		}
		seen = append(seen, Seen{clock[step.who], step.who, step.what})
	}

	for _, s := range seen {
		fmt.Printf("%-6s %d  %s\n", s.who, s.number, s.what)
	}
	fmt.Println()
	fmt.Println("one order for everybody, ties broken by name:")
	slices.SortFunc(seen, func(a, b Seen) int {
		if a.number != b.number {
			return a.number - b.number
		}
		return strings.Compare(a.who, b.who)
	})
	var order []string
	for _, s := range seen {
		order = append(order, fmt.Sprintf("%d%c", s.number, s.who[0]))
	}
	fmt.Println(strings.Join(order, " / "))
}

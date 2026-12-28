//@note The name of a letter is a struct, and Go compares structs by their content, so it can be the key of a map. The function maps.Copy is the whole merge, because a map keeps every key once.
// Letters with names. To merge two copies means to put their letters together.
package main

import (
	"cmp"
	"fmt"
	"maps"
	"slices"
)

type name struct {
	clock int // a number
	who   string
}

type letter struct {
	after name
	ch    string
}

type part struct {
	letters map[name]letter
	deleted map[name]bool
}

var start = name{}

func newestFirst(a, b name) int {
	return cmp.Or(cmp.Compare(b.clock, a.clock), cmp.Compare(b.who, a.who))
}

func (p part) walk(at name) string {
	out := ""
	if at != start && !p.deleted[at] {
		out = p.letters[at].ch
	}
	var children []name
	for n, l := range p.letters {
		if l.after == at {
			children = append(children, n)
		}
	}
	slices.SortFunc(children, newestFirst)
	for _, child := range children {
		out += p.walk(child)
	}
	return out
}

func (p part) show() string { return p.walk(start) }

func typed(who string, clock int, after name, word string) part {
	letters := map[name]letter{}
	for _, ch := range word {
		clock++
		letters[name{clock, who}] = letter{after, string(ch)}
		after = name{clock, who}
	}
	return part{letters: letters}
}

func merge(parts ...part) part {
	all := part{map[name]letter{}, map[name]bool{}}
	for _, p := range parts {
		maps.Copy(all.letters, p.letters)
		maps.Copy(all.deleted, p.deleted)
	}
	return all
}

func permutations(items []part) [][]part {
	if len(items) == 0 {
		return [][]part{{}}
	}
	var orders [][]part
	for i, first := range items {
		others := slices.Concat(items[:i], items[i+1:])
		for _, rest := range permutations(others) {
			orders = append(orders, append([]part{first}, rest...))
		}
	}
	return orders
}

func main() {
	i := name{2, "asha"}
	base := typed("asha", 0, start, "Hi you") // names (1, asha) to (6, asha)
	asha := typed("asha", 6, i, " dear")      // after the i, offline
	ben := typed("ben", 6, i, ", all")
	gone := part{deleted: map[name]bool{{4, "asha"}: true, {5, "asha"}: true, {6, "asha"}: true}} // Ben also deletes "you"
	fmt.Println("asha sees ", merge(base, asha).show())
	fmt.Println("ben sees  ", merge(base, ben, gone).show())

	parts := []part{base, asha, ben, gone, asha} // the last one comes twice
	results := map[string]bool{}
	for _, order := range permutations(parts) {
		results[merge(order...).show()] = true
	}
	all := merge(parts...)
	fmt.Printf("all 120 orders of arrival give: %q\n", slices.Collect(maps.Keys(results)))
	fmt.Println("letters kept for", len(all.show()), "visible ones:", len(all.letters))
}

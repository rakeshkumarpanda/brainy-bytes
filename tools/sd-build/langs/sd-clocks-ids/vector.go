//@note A name that is not in a Go map gives 0, which is exactly what a vector clock needs. The two String methods say how a clock and a version are printed.
//@varies A Go map has no order, so the names are printed sorted, and laptop stands before phone in every clock.
// Vector clocks: one counter for each participant. Now "neither knew of the other" becomes visible.
package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
)

type Clock map[string]int

func (c Clock) String() string {
	var parts []string
	for name, n := range c {
		parts = append(parts, fmt.Sprintf("%s: %d", name, n))
	}
	slices.Sort(parts)
	return "{" + strings.Join(parts, ", ") + "}"
}

type Version struct {
	clock Clock
	value string
}

func (v Version) String() string { return fmt.Sprintf("(%v, %s)", v.clock, v.value) }

func merge(a, b Clock) Clock {
	all := maps.Clone(a)
	for k, n := range b {
		all[k] = max(all[k], n)
	}
	return all
}

// notAfter says if no counter of a is larger than the one of b.
func notAfter(a, b Clock) bool {
	for k, n := range a {
		if n > b[k] {
			return false
		}
	}
	return true
}

func compare(a, b Clock) string {
	less, more := notAfter(a, b), notAfter(b, a)
	switch {
	case less && more:
		return "the same"
	case less:
		return "before"
	case more:
		return "after"
	}
	return "concurrent"
}

// Basket is one key in a store that keeps every version it cannot put in order.
type Basket struct {
	versions []Version
}

func (b *Basket) Read() (Clock, []string) {
	seen, values := Clock{}, []string{}
	for _, v := range b.versions {
		seen, values = merge(seen, v.clock), append(values, v.value)
	}
	return seen, values
}

func (b *Basket) Write(me string, seen Clock, value string) {
	clock := maps.Clone(seen)
	clock[me]++
	var kept []Version
	for _, v := range b.versions {
		if compare(v.clock, clock) != "before" {
			kept = append(kept, v)
		}
	}
	b.versions = append(kept, Version{clock, value})
}

func main() {
	b := &Basket{}
	b.Write("phone", Clock{}, "milk")
	fmt.Println("phone writes milk:            ", b.versions)
	seen, _ := b.Read() // both devices read this version
	b.Write("phone", seen, "milk, tea")
	fmt.Println("phone adds tea:               ", b.versions)
	b.Write("laptop", seen, "milk, rice") // the laptop did not know of the tea
	fmt.Println("laptop adds rice, unaware:")
	for _, v := range b.versions {
		fmt.Println("    ", v.clock, v.value)
	}
	fmt.Println("the two are", compare(b.versions[0].clock, b.versions[1].clock))
	seen, _ = b.Read()
	b.Write("phone", seen, "milk, tea, rice") // a person or a program has put them together
	fmt.Println("after merging:                ", b.versions)
}

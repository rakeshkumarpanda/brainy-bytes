// 2.1 Load balancers, proxies and gateways
// Program "maglev" in Go, from the Brainy Bytes System Design subject.
// Run it with go run maglev.go.

// The Maglev lookup table, with the small example of the paper: 3 backends, 7 slots.
package main

import "fmt"

const M = 7

type backend struct {
	name         string
	offset, skip int
}

func (b backend) slot(wish int) int { return (b.offset + wish*b.skip) % M }

func build(backends []backend) [M]string {
	var table [M]string                // an empty text means that the slot is free
	next := make([]int, len(backends)) // how far each backend is in its wish list
	filled := 0
	for {
		for i, b := range backends { // they take turns
			for table[b.slot(next[i])] != "" { // already taken, go to the next wish
				next[i]++
			}
			table[b.slot(next[i])] = b.name
			next[i]++
			filled++
			if filled == M {
				return table
			}
		}
	}
}

func main() {
	b0, b1, b2 := backend{"B0", 3, 4}, backend{"B1", 0, 2}, backend{"B2", 3, 1}
	for _, b := range []backend{b0, b1, b2} {
		wishes := ""
		for j := range M {
			if j > 0 {
				wishes += ", "
			}
			wishes += fmt.Sprint(b.slot(j))
		}
		fmt.Printf("%s wants the slots [%s]\n", b.name, wishes)
	}
	full := build([]backend{b0, b1, b2})
	less := build([]backend{b0, b2})

	slots, before, after, changed := "", "", "", 0
	for i := range M {
		slots += fmt.Sprintf(" %3d", i)
		before += fmt.Sprintf(" %3s", full[i])
		after += fmt.Sprintf(" %3s", less[i])
		if full[i] != less[i] && full[i] != "B1" {
			changed++
		}
	}
	fmt.Println("slot        " + slots)
	fmt.Println("all three   " + before)
	fmt.Println("without B1  " + after)
	fmt.Println("changed although B1 was not there:", changed)
}

// 8.7 Design payments, a wallet and a stock exchange
// Program "recon" in Go, from the Brainy Bytes System Design subject.
// Run it with go run recon.go.

// In the evening we compare our own book with the file of the bank, line by line.
package main

import (
	"fmt"
	"slices"
	"strings"
)

type line struct {
	ref    string
	amount int
}

func main() {
	ours := map[string]int{"p1": 45000, "p2": 12000, "p3": 8000, "p4": 30000, "p5": 2500} // payment -> paise
	bank := []line{{"p1", 45000}, {"p2", 12000}, {"p4", 3000}, {"p5", 2500}, {"p5", 2500}, {"p9", 7000}}

	ourTotal, bankTotal := 0, 0
	var refs []string
	for ref, amount := range ours {
		refs = append(refs, ref)
		ourTotal += amount
	}
	seen := map[string][]int{}
	for _, l := range bank {
		refs = append(refs, l.ref)
		seen[l.ref] = append(seen[l.ref], l.amount)
		bankTotal += l.amount
	}

	slices.Sort(refs)
	for _, ref := range slices.Compact(refs) { // Compact removes the double names from the sorted list
		mine, known := ours[ref]
		theirs := seen[ref]
		if known && slices.Equal(theirs, []int{mine}) {
			continue // the normal case, nothing to do
		}
		what, own := "different amount", fmt.Sprint(mine)
		switch {
		case !known:
			what, own = "the bank has it, we do not", "none"
		case len(theirs) == 0:
			what = "we have it, the bank does not"
		case len(theirs) > 1:
			what = "charged more than once"
		}
		fmt.Printf("%s: ours %s, bank %s: %s\n", ref, own, strings.ReplaceAll(fmt.Sprint(theirs), " ", ", "), what)
	}
	fmt.Println("our total", ourTotal, " bank total", bankTotal)
}

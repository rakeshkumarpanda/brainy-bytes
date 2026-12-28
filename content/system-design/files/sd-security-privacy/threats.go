// 7.8 Security and privacy architecture
// Program "threats" in Go, from the Brainy Bytes System Design subject.
// Run it with go run threats.go.

// From a drawing to a list of questions: every part, every kind of threat that fits it, the most exposed parts first.
package main

import (
	"cmp"
	"fmt"
	"slices"
	"strings"
)

var kinds = map[string]string{"person": "SR", "process": "STRIDE", "store": "TRID", "flow": "TID"}

var names = map[rune]string{
	'S': "spoofing", 'T': "tampering", 'R': "repudiation", 'I': "disclosure", 'D': "denial", 'E': "privilege",
}

type part struct {
	name, kind string
	outside    int // does it touch the outside world (0 or 1)
	harm       int // how bad is a loss (1 to 3)
}

func (p part) weight() int { return p.harm * (1 + p.outside) }

func main() {
	parts := []part{
		{"customer", "person", 0, 2}, {"customer to app", "flow", 1, 3}, {"app", "process", 1, 3},
		{"app to database", "flow", 0, 3}, {"database", "store", 0, 3}, {"test copy of the data", "store", 1, 3},
	}
	slices.SortFunc(parts, func(a, b part) int {
		return cmp.Or(cmp.Compare(b.weight(), a.weight()), cmp.Compare(b.name, a.name))
	})
	questions := 0
	for _, p := range parts {
		questions += len(kinds[p.kind])
	}
	fmt.Println("questions in all:", questions)
	for _, p := range parts {
		var threats []string
		for _, letter := range kinds[p.kind] {
			threats = append(threats, names[letter])
		}
		fmt.Printf("%d  %s: %s\n", p.weight(), p.name, strings.Join(threats, ", "))
	}
}

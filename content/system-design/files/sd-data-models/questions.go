// 3.2 Choosing a data model
// Program "questions" in Go, from the Brainy Bytes System Design subject.
// Run it with go run questions.go.

// The questions of one product with their rates. Which ones does each model answer with a single lookup?
package main

import (
	"fmt"
	"slices"
)

type question struct {
	name       string
	perSecond  int
	answeredBy []string
}

func main() {
	questions := []question{
		{"open one profile by its id", 4_000, []string{"document", "key value", "tables"}},
		{"log in: find a person by email", 300, []string{"tables"}},
		{"change the name of a company", 1, []string{"tables"}},
		{"all people of one company", 50, []string{"tables"}},
		{"friends of the friends of a person", 20, []string{"graph"}},
	}
	total := 0
	for _, q := range questions {
		total += q.perSecond
	}
	for _, model := range []string{"key value", "document", "tables", "graph"} {
		good, rate := 0, 0
		for _, q := range questions {
			if slices.Contains(q.answeredBy, model) {
				good++
				rate += q.perSecond
			}
		}
		share := 100 * float64(rate) / float64(total)
		fmt.Printf("%-10s answers %d of %d questions directly, %.1f%% of the traffic\n", model, good, len(questions), share)
	}
}

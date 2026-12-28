// 8.14 The low level design round
// Assignment: Settle the debts of a group. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-settle.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"maps"
	"slices"
)

type Expense struct {
	Payer  string
	Cents  int
	People []string
}

func settle(expenses []Expense) [][]any {
	balance := map[string]int{}
	for _, e := range expenses {
		balance[e.Payer] += e.Cents
		for i, person := range e.People {
			balance[person] -= e.Cents / len(e.People)
			if i < e.Cents%len(e.People) {
				balance[person]-- // one of the cents that are left over
			}
		}
	}
	names := slices.Sorted(maps.Keys(balance)) // in the order of the alphabet, so the first of two equal ones wins
	plan := [][]any{}
	for len(names) > 0 {
		poor, rich := names[0], names[0]
		for _, p := range names {
			if balance[p] < balance[poor] {
				poor = p
			}
			if balance[p] > balance[rich] {
				rich = p
			}
		}
		cents := min(-balance[poor], balance[rich])
		if cents <= 0 {
			break
		}
		balance[poor] += cents
		balance[rich] -= cents
		plan = append(plan, []any{poor, rich, cents})
	}
	return plan
}

func bbCheck(call, want string, test func() any) {
	defer func() {
		if problem := recover(); problem != nil {
			bfmt.Println("FAIL", call, "stopped with", problem)
		}
	}()
	var text bbytes.Buffer
	pen := bjson.NewEncoder(&text)
	pen.SetEscapeHTML(false)
	if problem := pen.Encode(test()); problem != nil {
		bfmt.Println("FAIL", call, "stopped with", problem)
		return
	}
	got := bstrings.TrimSpace(text.String())
	if got == want {
		bfmt.Println("PASS", call)
	} else {
		bfmt.Println("FAIL", call, "should give", want, "but it gave", got)
	}
}

func main() {
	bbCheck("settle([]Expense{{\"Ana\", 9000, []string{\"Ana\", \"Ben\", \"Cem\"}}})", "[[\"Ben\",\"Ana\",3000],[\"Cem\",\"Ana\",3000]]", func() any {
		return settle([]Expense{{"Ana", 9000, []string{"Ana", "Ben", "Cem"}}})
	})
	bbCheck("settle([]Expense{{\"Ana\", 1000, []string{\"Ana\", \"Ben\", \"Cem\"}}, {\"Ben\", 100, []string{\"Cem\"}}})", "[[\"Cem\",\"Ana\",433],[\"Ben\",\"Ana\",233]]", func() any {
		return settle([]Expense{{"Ana", 1000, []string{"Ana", "Ben", "Cem"}}, {"Ben", 100, []string{"Cem"}}})
	})
	bbCheck("settle([]Expense{{\"Ana\", 500, []string{\"Ben\"}}, {\"Ben\", 500, []string{\"Ana\"}}})", "[]", func() any {
		return settle([]Expense{{"Ana", 500, []string{"Ben"}}, {"Ben", 500, []string{"Ana"}}})
	})
	bbCheck("settle([]Expense{{\"Ana\", 500, []string{\"Ben\"}}, {\"Ben\", 500, []string{\"Cem\"}}})", "[[\"Cem\",\"Ana\",500]]", func() any {
		return settle([]Expense{{"Ana", 500, []string{"Ben"}}, {"Ben", 500, []string{"Cem"}}})
	})
}

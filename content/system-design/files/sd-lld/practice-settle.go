// 8.14 The low level design round
// Assignment: Settle the debts of a group. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-settle.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type Expense struct {
	Payer  string
	Cents  int
	People []string
}

func settle(expenses []Expense) [][]any {
	// your code here. A payment is []any{from, to, cents}
	return [][]any{{"", "", 0}}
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

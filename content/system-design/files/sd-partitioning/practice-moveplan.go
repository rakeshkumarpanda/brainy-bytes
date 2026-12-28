// 3.6 Partitioning and sharding
// Assignment: Move as few boxes as possible. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-moveplan.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "strings"

// Machine is one line of the table. The table is a slice, because its order counts.
type Machine struct {
	Name  string
	Boxes []int
}

type Move struct {
	Box      int
	From, To string
}

// lists writes every move as a list of three values, so that the tests can print them.
func lists(moves []Move) [][]any {
	rows := [][]any{}
	for _, m := range moves {
		rows = append(rows, []any{m.Box, m.From, m.To})
	}
	return rows
}

// eight is the table of the last test: eight machines with 15 boxes each.
func eight() []Machine {
	var table []Machine
	for i, name := range strings.Split("abcdefgh", "") {
		boxes := make([]int, 15)
		for n := range boxes {
			boxes[n] = i*15 + n
		}
		table = append(table, Machine{name, boxes})
	}
	return table
}

func plan(table []Machine, machines []string) []Move {
	// your code here
	return nil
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
	bbCheck("lists(plan([]Machine{{\"a\", []int{0, 1, 2}}, {\"b\", []int{3, 4, 5}}}, []string{\"a\", \"b\", \"c\"}))", "[[2,\"a\",\"c\"],[5,\"b\",\"c\"]]", func() any {
		return lists(plan([]Machine{{"a", []int{0, 1, 2}}, {"b", []int{3, 4, 5}}}, []string{"a", "b", "c"}))
	})
	bbCheck("lists(plan([]Machine{{\"a\", []int{0, 1}}, {\"b\", []int{2, 3}}}, []string{\"a\", \"b\"}))", "[]", func() any {
		return lists(plan([]Machine{{"a", []int{0, 1}}, {"b", []int{2, 3}}}, []string{"a", "b"}))
	})
	bbCheck("lists(plan([]Machine{{\"a\", []int{0, 1}}, {\"b\", []int{2, 3}}, {\"c\", []int{4, 5}}}, []string{\"a\", \"b\"}))", "[[5,\"c\",\"a\"],[4,\"c\",\"b\"]]", func() any {
		return lists(plan([]Machine{{"a", []int{0, 1}}, {"b", []int{2, 3}}, {"c", []int{4, 5}}}, []string{"a", "b"}))
	})
	bbCheck("lists(plan([]Machine{{\"a\", []int{0, 1, 2, 3, 4}}, {\"b\", nil}}, []string{\"a\", \"b\"}))", "[[4,\"a\",\"b\"],[3,\"a\",\"b\"]]", func() any {
		return lists(plan([]Machine{{"a", []int{0, 1, 2, 3, 4}}, {"b", nil}}, []string{"a", "b"}))
	})
	bbCheck("len(plan(eight(), strings.Split(\"abcdefghijkl\", \"\")))", "40", func() any {
		return len(plan(eight(), strings.Split("abcdefghijkl", "")))
	})
}

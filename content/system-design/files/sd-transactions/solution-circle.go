// 4.5 Isolation anomalies and distributed transactions
// Assignment: Could they have run one after the other. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-circle.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "strings"

type transaction struct{ reads, writes string } // every letter is the name of a row

func order(transactions []transaction) []int {
	n := len(transactions)
	before := make([]map[int]bool, n) // who must run before each one
	for i := range before {
		before[i] = map[int]bool{}
	}
	for a, first := range transactions {
		for b, second := range transactions {
			if a == b {
				continue
			}
			if strings.ContainsAny(first.writes, second.writes) {
				return nil
			}
			if strings.ContainsAny(first.reads, second.writes) {
				before[b][a] = true
			}
		}
	}
	var result []int
	done := make([]bool, n)
	for len(result) < n {
		next := -1
		for i := n - 1; i >= 0; i-- { // from the back, so the smallest free one stays
			free := !done[i]
			for a := range before[i] {
				free = free && done[a]
			}
			if free {
				next = i
			}
		}
		if next < 0 {
			return nil // everybody waits for somebody else: a circle
		}
		done[next] = true
		result = append(result, next)
	}
	return result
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
	bbCheck("order([]transaction{{\"xy\", \"x\"}, {\"xy\", \"y\"}})", "null", func() any {
		return order([]transaction{{"xy", "x"}, {"xy", "y"}})
	})
	bbCheck("order([]transaction{{\"y\", \"a\"}, {\"z\", \"y\"}, {\"\", \"z\"}})", "[0,1,2]", func() any {
		return order([]transaction{{"y", "a"}, {"z", "y"}, {"", "z"}})
	})
	bbCheck("order([]transaction{{\"\", \"z\"}, {\"z\", \"y\"}, {\"y\", \"a\"}})", "[2,1,0]", func() any {
		return order([]transaction{{"", "z"}, {"z", "y"}, {"y", "a"}})
	})
	bbCheck("order([]transaction{{\"a\", \"a\"}, {\"b\", \"b\"}})", "[0,1]", func() any {
		return order([]transaction{{"a", "a"}, {"b", "b"}})
	})
	bbCheck("order([]transaction{{\"\", \"x\"}, {\"\", \"x\"}})", "null", func() any {
		return order([]transaction{{"", "x"}, {"", "x"}})
	})
	bbCheck("order([]transaction{{\"b\", \"a\"}, {\"c\", \"b\"}, {\"a\", \"c\"}})", "null", func() any {
		return order([]transaction{{"b", "a"}, {"c", "b"}, {"a", "c"}})
	})
}

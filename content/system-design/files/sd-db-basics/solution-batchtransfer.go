// 3.1 Database basics for design
// Assignment: Transfers that happen completely or not at all. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-batchtransfer.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type transfer struct {
	source, target string
	amount         int
}

// both puts the two results of runBatch into one list, so that the tests can print them.
func both(accounts map[string]int, done []bool) []any { return []any{accounts, done} }

func copyOf(accounts map[string]int) map[string]int {
	result := map[string]int{}
	for name, balance := range accounts {
		result[name] = balance
	}
	return result
}

// apply carries out all transfers on the draft and says if every one was allowed.
func apply(draft map[string]int, transfers []transfer) bool {
	for _, t := range transfers {
		balance, known := draft[t.source]
		if _, target := draft[t.target]; !known || !target || balance < t.amount {
			return false
		}
		draft[t.source] -= t.amount
		draft[t.target] += t.amount
	}
	return true
}

func runBatch(accounts map[string]int, transactions [][]transfer) (map[string]int, []bool) {
	state := copyOf(accounts)
	done := []bool{}
	for _, transfers := range transactions {
		draft := copyOf(state)
		ok := apply(draft, transfers)
		if ok {
			state = draft
		}
		done = append(done, ok)
	}
	return state, done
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
	bbCheck("both(runBatch(map[string]int{\"a\": 100, \"b\": 0}, [][]transfer{{{\"a\", \"b\", 60}}, {{\"a\", \"b\", 60}}}))", "[{\"a\":40,\"b\":60},[true,false]]", func() any {
		return both(runBatch(map[string]int{"a": 100, "b": 0}, [][]transfer{{{"a", "b", 60}}, {{"a", "b", 60}}}))
	})
	bbCheck("both(runBatch(map[string]int{\"a\": 100, \"b\": 0, \"c\": 0}, [][]transfer{{{\"a\", \"b\", 50}, {\"b\", \"c\", 70}}, {{\"a\", \"c\", 10}}}))", "[{\"a\":90,\"b\":0,\"c\":10},[false,true]]", func() any {
		return both(runBatch(map[string]int{"a": 100, "b": 0, "c": 0}, [][]transfer{{{"a", "b", 50}, {"b", "c", 70}}, {{"a", "c", 10}}}))
	})
	bbCheck("both(runBatch(map[string]int{\"a\": 5}, [][]transfer{{{\"a\", \"x\", 1}}}))", "[{\"a\":5},[false]]", func() any {
		return both(runBatch(map[string]int{"a": 5}, [][]transfer{{{"a", "x", 1}}}))
	})
	bbCheck("both(runBatch(map[string]int{\"a\": 5}, nil))", "[{\"a\":5},[]]", func() any {
		return both(runBatch(map[string]int{"a": 5}, nil))
	})
}

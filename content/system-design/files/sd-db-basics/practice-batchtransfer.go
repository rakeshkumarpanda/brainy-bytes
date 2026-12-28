// 3.1 Database basics for design
// Assignment: Transfers that happen completely or not at all. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-batchtransfer.go.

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

func runBatch(accounts map[string]int, transactions [][]transfer) (map[string]int, []bool) {
	// your code here
	return accounts, nil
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

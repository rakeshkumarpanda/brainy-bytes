// 8.15 Staff level design
// Assignment: The longest chain. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-chain.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type piece struct {
	weeks int
	needs []string
}

// programme returns -1 as the end if pieces wait for each other in a circle.
func programme(work map[string]piece) (end int, critical []string) {
	// your code here
	return 99, []string{}
}

// both puts the two results into one list, so that a test can compare them. The tests print -1 as null.
func both(end int, critical []string) []any {
	if end == -1 {
		return []any{nil, critical}
	}
	return []any{end, critical}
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
	bbCheck("both(programme(map[string]piece{\"a\": {4, nil}, \"b\": {6, []string{\"a\"}}, \"c\": {9, []string{\"a\"}}, \"d\": {5, []string{\"b\"}}, \"e\": {3, []string{\"c\", \"d\"}}}))", "[18,[\"a\",\"b\",\"d\",\"e\"]]", func() any {
		return both(programme(map[string]piece{"a": {4, nil}, "b": {6, []string{"a"}}, "c": {9, []string{"a"}}, "d": {5, []string{"b"}}, "e": {3, []string{"c", "d"}}}))
	})
	bbCheck("both(programme(map[string]piece{\"end\": {1, []string{\"x\", \"y\"}}, \"x\": {2, nil}, \"y\": {2, nil}}))", "[3,[\"end\",\"x\",\"y\"]]", func() any {
		return both(programme(map[string]piece{"end": {1, []string{"x", "y"}}, "x": {2, nil}, "y": {2, nil}}))
	})
	bbCheck("both(programme(map[string]piece{\"a\": {1, []string{\"b\"}}, \"b\": {1, []string{\"a\"}}}))", "[null,[]]", func() any {
		return both(programme(map[string]piece{"a": {1, []string{"b"}}, "b": {1, []string{"a"}}}))
	})
	bbCheck("both(programme(nil))", "[0,[]]", func() any {
		return both(programme(nil))
	})
}

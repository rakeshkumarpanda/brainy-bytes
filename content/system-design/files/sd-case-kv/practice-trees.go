// 8.11 Design a distributed key value store
// Assignment: Compare two copies through a tree. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-trees.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// both puts the two results of compare into one list, so that the tests can print them.
func both(boxes []int, compared int) []any { return []any{boxes, compared} }

func compare(a, b []string) (boxes []int, compared int) {
	// your code here
	return []int{}, 0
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
	bbCheck("both(compare([]string{\"a\", \"b\", \"c\", \"d\", \"e\", \"f\", \"g\", \"h\"}, []string{\"a\", \"b\", \"c\", \"d\", \"X\", \"f\", \"g\", \"h\"}))", "[[4],7]", func() any {
		return both(compare([]string{"a", "b", "c", "d", "e", "f", "g", "h"}, []string{"a", "b", "c", "d", "X", "f", "g", "h"}))
	})
	bbCheck("both(compare([]string{\"a\", \"b\", \"c\", \"d\", \"e\", \"f\", \"g\", \"h\"}, []string{\"a\", \"b\", \"c\", \"d\", \"e\", \"f\", \"g\", \"h\"}))", "[[],1]", func() any {
		return both(compare([]string{"a", "b", "c", "d", "e", "f", "g", "h"}, []string{"a", "b", "c", "d", "e", "f", "g", "h"}))
	})
	bbCheck("both(compare([]string{\"a\", \"b\", \"c\", \"d\"}, []string{\"X\", \"b\", \"c\", \"d\"}))", "[[0],5]", func() any {
		return both(compare([]string{"a", "b", "c", "d"}, []string{"X", "b", "c", "d"}))
	})
	bbCheck("both(compare([]string{\"a\", \"b\", \"c\", \"d\"}, []string{\"X\", \"b\", \"c\", \"Y\"}))", "[[0,3],7]", func() any {
		return both(compare([]string{"a", "b", "c", "d"}, []string{"X", "b", "c", "Y"}))
	})
	bbCheck("both(compare([]string{\"a\"}, []string{\"b\"}))", "[[0],1]", func() any {
		return both(compare([]string{"a"}, []string{"b"}))
	})
}

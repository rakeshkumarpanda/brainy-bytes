// 2.7 Search and typeahead
// Assignment: Merge the hits of the shards, with a bookmark. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-mergetask.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// A Hit is {score, page}.
type Hit [2]int

// after is nil for the first page.
func nextPage(shards [][]Hit, size int, after *Hit) []Hit {
	// your code here. Begin with sent := []Hit{}, because nil is not an empty list in JSON
	return []Hit{{0, 0}}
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
	bbCheck("nextPage([][]Hit{{{9, 1}, {5, 4}}, {{8, 2}, {7, 3}}}, 2, nil)", "[[9,1],[8,2]]", func() any {
		return nextPage([][]Hit{{{9, 1}, {5, 4}}, {{8, 2}, {7, 3}}}, 2, nil)
	})
	bbCheck("nextPage([][]Hit{{{9, 1}, {5, 4}}, {{8, 2}, {7, 3}}}, 2, &Hit{8, 2})", "[[7,3],[5,4]]", func() any {
		return nextPage([][]Hit{{{9, 1}, {5, 4}}, {{8, 2}, {7, 3}}}, 2, &Hit{8, 2})
	})
	bbCheck("nextPage([][]Hit{{{5, 1}, {5, 3}}, {{5, 2}, {4, 9}}}, 2, &Hit{5, 1})", "[[5,2],[5,3]]", func() any {
		return nextPage([][]Hit{{{5, 1}, {5, 3}}, {{5, 2}, {4, 9}}}, 2, &Hit{5, 1})
	})
	bbCheck("nextPage([][]Hit{{}, {{1, 7}}}, 5, nil)", "[[1,7]]", func() any {
		return nextPage([][]Hit{{}, {{1, 7}}}, 5, nil)
	})
	bbCheck("nextPage([][]Hit{{{3, 1}}}, 2, &Hit{3, 1})", "[]", func() any {
		return nextPage([][]Hit{{{3, 1}}}, 2, &Hit{3, 1})
	})
}

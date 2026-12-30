// 2.7 Search and typeahead
// Assignment: Merge the hits of the shards, with a bookmark. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-mergetask.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "sort"

// A Hit is {score, page}.
type Hit [2]int

// before says whether a stands in front of b.
func before(a, b Hit) bool {
	if a[0] != b[0] {
		return a[0] > b[0]
	}
	return a[1] < b[1]
}

// after is nil for the first page.
func nextPage(shards [][]Hit, size int, after *Hit) []Hit {
	sent := []Hit{}
	for _, hits := range shards {
		taken := 0
		for _, hit := range hits {
			if taken < size && (after == nil || before(*after, hit)) {
				sent = append(sent, hit)
				taken++
			}
		}
	}
	sort.Slice(sent, func(i, j int) bool { return before(sent[i], sent[j]) })
	return sent[:min(size, len(sent))]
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

// 8.11 Design a distributed key value store
// Assignment: Compare two copies through a tree. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-trees.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

// both puts the two results of compare into one list, so that the tests can print them.
func both(boxes []int, compared int) []any { return []any{boxes, compared} }

func tree(level []string) [][]string {
	levels := [][]string{level}
	for len(level) > 1 {
		var above []string
		for i := 0; i < len(level); i += 2 {
			above = append(above, "("+level[i]+level[i+1]+")")
		}
		level = above
		levels = append(levels, level)
	}
	slices.Reverse(levels) // the top comes first
	return levels
}

func compare(a, b []string) (boxes []int, compared int) {
	left, right := tree(a), tree(b)
	look := []int{0}
	for depth := range left {
		compared += len(look)
		boxes = []int{}
		for _, i := range look {
			if left[depth][i] != right[depth][i] {
				boxes = append(boxes, i)
			}
		}
		look = nil
		for _, i := range boxes {
			look = append(look, 2*i, 2*i+1)
		}
	}
	return boxes, compared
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

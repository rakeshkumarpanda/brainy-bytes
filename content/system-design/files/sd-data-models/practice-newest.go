// 3.2 Choosing a data model
// Assignment: The newest messages across buckets. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-newest.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type key struct {
	channel string
	bucket  int
}

// both puts the two results of newest into one list, so that the tests can print them.
func both(messages []int, asked int) []any { return []any{messages, asked} }

func newest(partitions map[key][]int, channel string, bucket, n int) ([]int, int) {
	// your code here
	return nil, 0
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
	bbCheck("both(newest(map[key][]int{{\"a\", 2}: {21, 22}, {\"a\", 1}: {11, 12, 13}}, \"a\", 2, 3))", "[[22,21,13],2]", func() any {
		return both(newest(map[key][]int{{"a", 2}: {21, 22}, {"a", 1}: {11, 12, 13}}, "a", 2, 3))
	})
	bbCheck("both(newest(map[key][]int{{\"a\", 2}: {21, 22, 23}}, \"a\", 2, 2))", "[[23,22],1]", func() any {
		return both(newest(map[key][]int{{"a", 2}: {21, 22, 23}}, "a", 2, 2))
	})
	bbCheck("both(newest(map[key][]int{{\"a\", 0}: {1}}, \"a\", 3, 5))", "[[1],4]", func() any {
		return both(newest(map[key][]int{{"a", 0}: {1}}, "a", 3, 5))
	})
	bbCheck("both(newest(map[key][]int{{\"b\", 1}: {5}}, \"a\", 1, 1))", "[[],2]", func() any {
		return both(newest(map[key][]int{{"b", 1}: {5}}, "a", 1, 1))
	})
}

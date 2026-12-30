// 8.9 Design a web crawler and a job scheduler
// Assignment: Plan the visits. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-visits.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// A visit holds two values: the second and the site.
type visit [2]any

func visits(pages []string, gap int) []visit {
	// your code here. visit{0, "a"} is one visit
	return []visit{{-1, "?"}}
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
	bbCheck("visits([]string{\"a\", \"a\", \"b\"}, 5)", "[[0,\"a\"],[1,\"b\"],[5,\"a\"]]", func() any {
		return visits([]string{"a", "a", "b"}, 5)
	})
	bbCheck("visits([]string{\"a\", \"a\", \"b\", \"b\", \"c\"}, 3)", "[[0,\"a\"],[1,\"b\"],[2,\"c\"],[3,\"a\"],[4,\"b\"]]", func() any {
		return visits([]string{"a", "a", "b", "b", "c"}, 3)
	})
	bbCheck("visits([]string{\"a\", \"a\"}, 1)", "[[0,\"a\"],[1,\"a\"]]", func() any {
		return visits([]string{"a", "a"}, 1)
	})
	bbCheck("visits([]string{}, 5)", "[]", func() any {
		return visits([]string{}, 5)
	})
}

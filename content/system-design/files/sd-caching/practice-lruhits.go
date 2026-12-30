// 2.2 Caching patterns and failures
// Assignment: Replay a day through LRU. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-lruhits.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func lruHits(reads []string, size int) int {
	// your code here
	return -1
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
	bbCheck("lruHits([]string{\"A\", \"B\", \"C\", \"A\", \"D\", \"E\", \"A\"}, 3)", "2", func() any {
		return lruHits([]string{"A", "B", "C", "A", "D", "E", "A"}, 3)
	})
	bbCheck("lruHits([]string{\"A\", \"A\", \"B\", \"A\", \"B\", \"C\", \"D\", \"A\", \"B\", \"E\", \"F\", \"A\", \"B\"}, 3)", "3", func() any {
		return lruHits([]string{"A", "A", "B", "A", "B", "C", "D", "A", "B", "E", "F", "A", "B"}, 3)
	})
	bbCheck("lruHits([]string{\"A\", \"B\", \"A\", \"B\"}, 1)", "0", func() any {
		return lruHits([]string{"A", "B", "A", "B"}, 1)
	})
	bbCheck("lruHits([]string{\"A\", \"A\", \"A\", \"A\"}, 0)", "0", func() any {
		return lruHits([]string{"A", "A", "A", "A"}, 0)
	})
}

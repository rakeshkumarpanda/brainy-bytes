// 5.2 Idempotency, the outbox, CDC and exactly once
// Assignment: The relay and its crashes. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-relay.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// carry returns two lists: what is in the log, and what a reader with an inbox has handled.
func carry(notes []int, batch int, crashes ...int) [2][]int {
	log, handled := []int{}, []int{}
	// your code here
	return [2][]int{log, handled}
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
	bbCheck("carry([]int{1, 2, 3}, 2)", "[[1,2,3],[1,2,3]]", func() any {
		return carry([]int{1, 2, 3}, 2)
	})
	bbCheck("carry([]int{1, 2, 3}, 2, 1)", "[[1,2,1,2,3],[1,2,3]]", func() any {
		return carry([]int{1, 2, 3}, 2, 1)
	})
	bbCheck("carry([]int{1, 2, 3}, 3, 1, 2)", "[[1,2,3,1,2,3,1,2,3],[1,2,3]]", func() any {
		return carry([]int{1, 2, 3}, 3, 1, 2)
	})
	bbCheck("carry([]int{5, 6}, 1, 2)", "[[5,6,6],[5,6]]", func() any {
		return carry([]int{5, 6}, 1, 2)
	})
	bbCheck("carry(nil, 2, 1)", "[[],[]]", func() any {
		return carry(nil, 2, 1)
	})
}

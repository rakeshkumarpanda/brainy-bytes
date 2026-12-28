// 2.5 Queues and async work
// Assignment: Play a queue with a visibility timeout. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-visible.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

const never = 1_000_000_000 // stands in crashes for a worker that never crashes

func deliveries(job, timeout int, crashes []int) int {
	// your code here
	return 0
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
	bbCheck("deliveries(4, 6, []int{})", "1", func() any {
		return deliveries(4, 6, []int{})
	})
	bbCheck("deliveries(4, 6, []int{2})", "2", func() any {
		return deliveries(4, 6, []int{2})
	})
	bbCheck("deliveries(9, 6, []int{})", "2", func() any {
		return deliveries(9, 6, []int{})
	})
	bbCheck("deliveries(6, 6, []int{never})", "1", func() any {
		return deliveries(6, 6, []int{never})
	})
	bbCheck("deliveries(4, 6, []int{1, 3, 0})", "4", func() any {
		return deliveries(4, 6, []int{1, 3, 0})
	})
	bbCheck("deliveries(13, 6, []int{})", "3", func() any {
		return deliveries(13, 6, []int{})
	})
}

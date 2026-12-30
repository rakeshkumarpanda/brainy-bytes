// 5.1 Logs, Kafka and brokers
// Assignment: What a crash repeats. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-repeat.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func handled(total, every int, crashes ...int) []int {
	times := make([]int, total)
	// your code here
	return times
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
	bbCheck("handled(5, 2)", "[1,1,1,1,1]", func() any {
		return handled(5, 2)
	})
	bbCheck("handled(5, 2, 3)", "[1,1,2,1,1]", func() any {
		return handled(5, 2, 3)
	})
	bbCheck("handled(6, 3, 2, 2)", "[3,3,1,1,1,1]", func() any {
		return handled(6, 3, 2, 2)
	})
	bbCheck("handled(6, 1, 2)", "[1,2,1,1,1,1]", func() any {
		return handled(6, 1, 2)
	})
	bbCheck("handled(4, 10, 4, 4)", "[3,3,3,3]", func() any {
		return handled(4, 10, 4, 4)
	})
	bbCheck("handled(3, 2, 9)", "[1,1,1]", func() any {
		return handled(3, 2, 9)
	})
}

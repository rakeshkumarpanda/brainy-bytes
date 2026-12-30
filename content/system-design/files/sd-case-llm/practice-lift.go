// 8.12 Design an LLM gateway and the path to the GPU
// Assignment: The chair lift with a limited memory. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-lift.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// Request says how many blocks the prompt and the answer need.
type Request struct{ Prompt, Answer int }

func serve(requests []Request, blocks int) []int {
	// your code here
	return []int{-1}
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
	bbCheck("serve([]Request{{2, 1}, {2, 2}, {2, 1}}, 6)", "[1,2,3]", func() any {
		return serve([]Request{{2, 1}, {2, 2}, {2, 1}}, 6)
	})
	bbCheck("serve([]Request{{4, 2}, {4, 1}, {1, 1}}, 6)", "[2,3,4]", func() any {
		return serve([]Request{{4, 2}, {4, 1}, {1, 1}}, 6)
	})
	bbCheck("serve([]Request{{1, 1}, {1, 1}, {1, 1}}, 100)", "[1,1,1]", func() any {
		return serve([]Request{{1, 1}, {1, 1}, {1, 1}}, 100)
	})
	bbCheck("serve(nil, 5)", "[]", func() any {
		return serve(nil, 5)
	})
}

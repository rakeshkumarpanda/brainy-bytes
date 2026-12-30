// 8.12 Design an LLM gateway and the path to the GPU
// Assignment: A budget with loans. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-loans.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// Kind is "ask" or "done".
type Event struct {
	Kind, ID string
	Tokens   int
}

func budget(limit int, events []Event) []any {
	// your code here. Return []any{passed, used, lent}
	return []any{[]string{}, 0, -1}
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
	bbCheck("budget(100, []Event{{\"ask\", \"a\", 60}, {\"ask\", \"b\", 60}, {\"done\", \"a\", 30}, {\"ask\", \"c\", 60}})", "[[\"a\",\"c\"],30,60]", func() any {
		return budget(100, []Event{{"ask", "a", 60}, {"ask", "b", 60}, {"done", "a", 30}, {"ask", "c", 60}})
	})
	bbCheck("budget(100, []Event{{\"ask\", \"a\", 100}, {\"done\", \"a\", 10}, {\"done\", \"a\", 10}})", "[[\"a\"],10,0]", func() any {
		return budget(100, []Event{{"ask", "a", 100}, {"done", "a", 10}, {"done", "a", 10}})
	})
	bbCheck("budget(50, []Event{{\"ask\", \"a\", 51}, {\"done\", \"a\", 40}})", "[[],0,0]", func() any {
		return budget(50, []Event{{"ask", "a", 51}, {"done", "a", 40}})
	})
	bbCheck("budget(10, nil)", "[[],0,0]", func() any {
		return budget(10, nil)
	})
}

// 8.4 Collaborative editing and offline sync
// Assignment: What to do with each file. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-plan.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type files map[string]int // file name -> version. A file that does not exist gives 0

// plan returns texts such as "a: download", because a map of Go has no order.
// Begin with the files of the laptop and go on with the files that only the server has.
func plan(agreed, laptop, server files) []string {
	// your code here
	return []string{"?"}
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
	bbCheck("plan(files{\"a\": 1}, files{\"a\": 1}, files{\"a\": 2})", "[\"a: download\"]", func() any {
		return plan(files{"a": 1}, files{"a": 1}, files{"a": 2})
	})
	bbCheck("plan(files{\"a\": 1, \"b\": 1}, files{\"a\": 1}, files{\"b\": 1})", "[\"a: delete here\",\"b: delete there\"]", func() any {
		return plan(files{"a": 1, "b": 1}, files{"a": 1}, files{"b": 1})
	})
	bbCheck("plan(files{}, files{\"n\": 1}, files{\"m\": 1})", "[\"n: upload\",\"m: download\"]", func() any {
		return plan(files{}, files{"n": 1}, files{"m": 1})
	})
	bbCheck("plan(files{\"p\": 1}, files{\"p\": 2}, files{\"p\": 3})", "[\"p: keep both\"]", func() any {
		return plan(files{"p": 1}, files{"p": 2}, files{"p": 3})
	})
	bbCheck("plan(files{\"p\": 1, \"q\": 1}, files{\"p\": 2}, files{\"q\": 2})", "[\"p: upload\",\"q: download\"]", func() any {
		return plan(files{"p": 1, "q": 1}, files{"p": 2}, files{"q": 2})
	})
	bbCheck("plan(files{\"s\": 1}, files{\"s\": 5}, files{\"s\": 5})", "[]", func() any {
		return plan(files{"s": 1}, files{"s": 5}, files{"s": 5})
	})
}

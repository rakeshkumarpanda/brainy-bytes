// 2.2 Caching patterns and failures
// Assignment: A copy with two limits. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-softttl.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// noCopy is the age when there is no copy.
const noCopy = -1

func decide(age, soft, hard int, lockFree, dbOk bool) string {
	switch {
	case age != noCopy && age < soft:
		return "fresh"
	case age != noCopy && age < hard && lockFree && dbOk:
		return "old and renew"
	case age != noCopy && age < hard:
		return "old"
	case !dbOk:
		return "error"
	case lockFree:
		return "build"
	default:
		return "wait"
	}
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
	bbCheck("decide(10, 60, 600, true, true)", "\"fresh\"", func() any {
		return decide(10, 60, 600, true, true)
	})
	bbCheck("decide(90, 60, 600, true, true)", "\"old and renew\"", func() any {
		return decide(90, 60, 600, true, true)
	})
	bbCheck("decide(90, 60, 600, true, false)", "\"old\"", func() any {
		return decide(90, 60, 600, true, false)
	})
	bbCheck("decide(noCopy, 60, 600, false, true)", "\"wait\"", func() any {
		return decide(noCopy, 60, 600, false, true)
	})
	bbCheck("decide(700, 60, 600, true, false)", "\"error\"", func() any {
		return decide(700, 60, 600, true, false)
	})
	bbCheck("decide(600, 60, 600, true, true)", "\"build\"", func() any {
		return decide(600, 60, 600, true, true)
	})
}

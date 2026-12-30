// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Assignment: What does the returning client get?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-resume.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type event struct {
	number int
	text   string
}

// resume returns a []string or the single text "load", so the type of the result is any.
func resume(memory []event, newest, last int) any {
	missed := []string{} // an empty slice and not nil, so the result is [] when nothing was missed
	for _, e := range memory {
		if e.number > last {
			missed = append(missed, e.text)
		}
	}
	if len(missed) != newest-last { // there must be exactly this many. A client from the future gives a number below zero
		return "load"
	}
	return missed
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
	bbCheck("resume([]event{{4, \"d\"}, {5, \"e\"}}, 5, 3)", "[\"d\",\"e\"]", func() any {
		return resume([]event{{4, "d"}, {5, "e"}}, 5, 3)
	})
	bbCheck("resume([]event{{4, \"d\"}, {5, \"e\"}}, 5, 5)", "[]", func() any {
		return resume([]event{{4, "d"}, {5, "e"}}, 5, 5)
	})
	bbCheck("resume([]event{{4, \"d\"}, {5, \"e\"}}, 5, 2)", "\"load\"", func() any {
		return resume([]event{{4, "d"}, {5, "e"}}, 5, 2)
	})
	bbCheck("resume([]event{{4, \"d\"}, {5, \"e\"}}, 5, 9)", "\"load\"", func() any {
		return resume([]event{{4, "d"}, {5, "e"}}, 5, 9)
	})
	bbCheck("resume([]event{}, 5, 5)", "[]", func() any {
		return resume([]event{}, 5, 5)
	})
	bbCheck("resume([]event{}, 5, 4)", "\"load\"", func() any {
		return resume([]event{}, 5, 4)
	})
	bbCheck("resume([]event{{4, \"d\"}, {5, \"e\"}}, 5, 4)", "[\"e\"]", func() any {
		return resume([]event{{4, "d"}, {5, "e"}}, 5, 4)
	})
}

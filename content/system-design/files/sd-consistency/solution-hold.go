// 4.3 Consistency: what readers may expect
// Assignment: A copy that waits for reasons. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-hold.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

type message struct {
	writer string
	number int
	seen   map[string]int
}

type pair [2]any // writer and number, for example pair{"asha", 1}

func deliver(messages []message) []pair {
	out := []pair{}
	shown := map[string]int{} // writer -> the last number that was shown
	var waiting []message
	free := func(m message) bool {
		if m.number != shown[m.writer]+1 {
			return false
		}
		for writer, n := range m.seen {
			if shown[writer] < n {
				return false
			}
		}
		return true
	}
	for _, m := range messages {
		waiting = append(waiting, m)
		for { // one message can set free several others
			at := slices.IndexFunc(waiting, free)
			if at < 0 {
				break
			}
			ready := waiting[at]
			waiting = slices.Delete(waiting, at, at+1)
			shown[ready.writer] = ready.number
			out = append(out, pair{ready.writer, ready.number})
		}
	}
	return out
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
	bbCheck("deliver([]message{{\"asha\", 1, nil}, {\"bilal\", 1, map[string]int{\"asha\": 2}}, {\"asha\", 2, nil}})", "[[\"asha\",1],[\"asha\",2],[\"bilal\",1]]", func() any {
		return deliver([]message{{"asha", 1, nil}, {"bilal", 1, map[string]int{"asha": 2}}, {"asha", 2, nil}})
	})
	bbCheck("deliver([]message{{\"asha\", 2, nil}, {\"chen\", 1, nil}, {\"asha\", 1, nil}})", "[[\"chen\",1],[\"asha\",1],[\"asha\",2]]", func() any {
		return deliver([]message{{"asha", 2, nil}, {"chen", 1, nil}, {"asha", 1, nil}})
	})
	bbCheck("deliver([]message{{\"asha\", 1, nil}, {\"asha\", 1, nil}, {\"asha\", 2, nil}})", "[[\"asha\",1],[\"asha\",2]]", func() any {
		return deliver([]message{{"asha", 1, nil}, {"asha", 1, nil}, {"asha", 2, nil}})
	})
	bbCheck("deliver([]message{{\"c\", 1, map[string]int{\"b\": 1}}, {\"b\", 1, map[string]int{\"a\": 1}}, {\"a\", 1, nil}})", "[[\"a\",1],[\"b\",1],[\"c\",1]]", func() any {
		return deliver([]message{{"c", 1, map[string]int{"b": 1}}, {"b", 1, map[string]int{"a": 1}}, {"a", 1, nil}})
	})
	bbCheck("deliver([]message{{\"a\", 2, nil}, {\"b\", 1, map[string]int{\"a\": 2}}})", "[]", func() any {
		return deliver([]message{{"a", 2, nil}, {"b", 1, map[string]int{"a": 2}}})
	})
}

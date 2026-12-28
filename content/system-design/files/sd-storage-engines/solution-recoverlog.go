// 3.3 Logs, LSM trees and B-trees
// Assignment: Recovery from the log. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-recoverlog.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// kind is "set", "commit" or "damaged". Only a set has a page and a value.
type entry struct {
	kind  string
	tx    int
	page  string
	value int
}

func recoverPages(disk map[string]int, log []entry) map[string]int {
	done := map[int]bool{}
	for i, e := range log {
		if e.kind == "damaged" {
			log = log[:i] // nothing after a damaged entry can be trusted
			break
		}
		if e.kind == "commit" {
			done[e.tx] = true
		}
	}
	pages := map[string]int{}
	for page, value := range disk {
		pages[page] = value
	}
	for _, e := range log {
		if e.kind == "set" && done[e.tx] {
			pages[e.page] = e.value
		}
	}
	return pages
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
	bbCheck("recoverPages(map[string]int{\"a\": 5, \"b\": 3}, []entry{{\"set\", 1, \"a\", 4}, {\"set\", 1, \"b\", 4}, {kind: \"commit\", tx: 1}})", "{\"a\":4,\"b\":4}", func() any {
		return recoverPages(map[string]int{"a": 5, "b": 3}, []entry{{"set", 1, "a", 4}, {"set", 1, "b", 4}, {kind: "commit", tx: 1}})
	})
	bbCheck("recoverPages(map[string]int{\"a\": 4, \"b\": 3}, []entry{{\"set\", 1, \"a\", 4}, {\"set\", 1, \"b\", 4}, {kind: \"commit\", tx: 1}, {\"set\", 2, \"a\", 1}})", "{\"a\":4,\"b\":4}", func() any {
		return recoverPages(map[string]int{"a": 4, "b": 3}, []entry{{"set", 1, "a", 4}, {"set", 1, "b", 4}, {kind: "commit", tx: 1}, {"set", 2, "a", 1}})
	})
	bbCheck("recoverPages(map[string]int{\"a\": 5}, []entry{{\"set\", 1, \"a\", 4}, {kind: \"damaged\"}})", "{\"a\":5}", func() any {
		return recoverPages(map[string]int{"a": 5}, []entry{{"set", 1, "a", 4}, {kind: "damaged"}})
	})
	bbCheck("recoverPages(map[string]int{\"a\": 0}, []entry{{\"set\", 1, \"a\", 7}, {\"set\", 2, \"a\", 9}, {kind: \"commit\", tx: 2}, {kind: \"commit\", tx: 1}})", "{\"a\":9}", func() any {
		return recoverPages(map[string]int{"a": 0}, []entry{{"set", 1, "a", 7}, {"set", 2, "a", 9}, {kind: "commit", tx: 2}, {kind: "commit", tx: 1}})
	})
	bbCheck("recoverPages(map[string]int{\"a\": 5}, []entry{{\"set\", 1, \"a\", 4}, {kind: \"damaged\"}, {kind: \"commit\", tx: 1}})", "{\"a\":5}", func() any {
		return recoverPages(map[string]int{"a": 5}, []entry{{"set", 1, "a", 4}, {kind: "damaged"}, {kind: "commit", tx: 1}})
	})
}

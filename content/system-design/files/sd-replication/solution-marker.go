// 3.5 Replication
// Assignment: A reader that never goes back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-marker.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type Server struct {
	Name  string
	LSN   int
	LagMs int
}

type Event struct {
	Kind string // "write" or "read"
	LSN  int    // only used by a write
}

func choose(marker int, copies []Server, primary Server) string {
	best, found := primary, false
	for _, c := range copies {
		if c.LSN >= marker && (!found || c.LagMs < best.LagMs) {
			best, found = c, true
		}
	}
	return best.Name
}

func session(events []Event, copies []Server, primary Server) []string {
	position := map[string]int{primary.Name: primary.LSN}
	for _, c := range copies {
		position[c.Name] = c.LSN
	}
	marker := 0
	var answers []string
	for _, event := range events {
		if event.Kind == "write" {
			marker = max(marker, event.LSN)
			continue
		}
		name := choose(marker, copies, primary)
		marker = max(marker, position[name])
		answers = append(answers, name)
	}
	return answers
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
	bbCheck("choose(100, []Server{{\"a\", 90, 1}, {\"b\", 120, 5}}, Server{\"p\", 130, 2})", "\"b\"", func() any {
		return choose(100, []Server{{"a", 90, 1}, {"b", 120, 5}}, Server{"p", 130, 2})
	})
	bbCheck("choose(125, []Server{{\"a\", 90, 1}, {\"b\", 120, 5}}, Server{\"p\", 130, 2})", "\"p\"", func() any {
		return choose(125, []Server{{"a", 90, 1}, {"b", 120, 5}}, Server{"p", 130, 2})
	})
	bbCheck("choose(0, []Server{{\"a\", 90, 5}, {\"b\", 120, 5}}, Server{\"p\", 130, 2})", "\"a\"", func() any {
		return choose(0, []Server{{"a", 90, 5}, {"b", 120, 5}}, Server{"p", 130, 2})
	})
	bbCheck("session([]Event{{Kind: \"read\"}, {\"write\", 110}, {Kind: \"read\"}, {\"write\", 130}, {Kind: \"read\"}}, []Server{{\"a\", 90, 1}, {\"b\", 120, 5}}, Server{\"p\", 130, 2})", "[\"a\",\"b\",\"p\"]", func() any {
		return session([]Event{{Kind: "read"}, {"write", 110}, {Kind: "read"}, {"write", 130}, {Kind: "read"}}, []Server{{"a", 90, 1}, {"b", 120, 5}}, Server{"p", 130, 2})
	})
	bbCheck("session([]Event{{\"write\", 100}, {Kind: \"read\"}, {Kind: \"read\"}}, []Server{{\"a\", 99, 1}, {\"b\", 120, 9}, {\"c\", 100, 9}}, Server{\"p\", 130, 2})", "[\"b\",\"b\"]", func() any {
		return session([]Event{{"write", 100}, {Kind: "read"}, {Kind: "read"}}, []Server{{"a", 99, 1}, {"b", 120, 9}, {"c", 100, 9}}, Server{"p", 130, 2})
	})
}

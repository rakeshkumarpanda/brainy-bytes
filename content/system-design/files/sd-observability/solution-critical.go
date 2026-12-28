// 7.1 Observability: seeing inside a running system
// Assignment: The critical path of a trace. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-critical.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"fmt"
	"strings"
)

// The first span has no parent, so its parent is an empty text.
type span struct {
	id, parent string
	start, end int
}

func selfTimes(spans []span) map[string]int {
	own := map[string]int{}
	for _, s := range spans {
		own[s.id] = s.end - s.start
	}
	for _, s := range spans {
		if s.parent != "" {
			own[s.parent] -= s.end - s.start
		}
	}
	return own
}

// check writes the times as text for the tests, in the order of the spans.
func check(spans []span) string {
	own := selfTimes(spans)
	parts := []string{}
	for _, s := range spans {
		parts = append(parts, fmt.Sprintf("%s: %d", s.id, own[s.id]))
	}
	return "{" + strings.Join(parts, ", ") + "}"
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
	bbCheck("check([]span{{\"a\", \"\", 0, 100}})", "\"{a: 100}\"", func() any {
		return check([]span{{"a", "", 0, 100}})
	})
	bbCheck("check([]span{{\"a\", \"\", 0, 100}, {\"b\", \"a\", 20, 80}})", "\"{a: 40, b: 60}\"", func() any {
		return check([]span{{"a", "", 0, 100}, {"b", "a", 20, 80}})
	})
	bbCheck("check([]span{{\"g\", \"\", 0, 260}, {\"o\", \"g\", 20, 250}, {\"s\", \"o\", 50, 90}, {\"p\", \"o\", 90, 250}})", "\"{g: 30, o: 30, s: 40, p: 160}\"", func() any {
		return check([]span{{"g", "", 0, 260}, {"o", "g", 20, 250}, {"s", "o", 50, 90}, {"p", "o", 90, 250}})
	})
	bbCheck("check([]span{})", "\"{}\"", func() any {
		return check([]span{})
	})
}

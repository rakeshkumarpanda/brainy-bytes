// 5.2 Idempotency, the outbox, CDC and exactly once
// Assignment: A memory that forgets in time. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-window.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type event struct {
	minute int
	id     string
	rupees int
}

func total(events []event, window int) int {
	counted := map[string]int{} // id -> minute in which it was counted
	result := 0
	for _, e := range events {
		if before, known := counted[e.id]; known && e.minute-before < window {
			continue
		}
		counted[e.id] = e.minute
		result += e.rupees
	}
	return result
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
	bbCheck("total([]event{{0, \"a\", 10}, {1, \"a\", 10}}, 5)", "10", func() any {
		return total([]event{{0, "a", 10}, {1, "a", 10}}, 5)
	})
	bbCheck("total([]event{{0, \"a\", 10}, {5, \"a\", 10}}, 5)", "20", func() any {
		return total([]event{{0, "a", 10}, {5, "a", 10}}, 5)
	})
	bbCheck("total([]event{{0, \"a\", 10}, {4, \"a\", 10}, {6, \"a\", 10}}, 5)", "20", func() any {
		return total([]event{{0, "a", 10}, {4, "a", 10}, {6, "a", 10}}, 5)
	})
	bbCheck("total([]event{{0, \"a\", 10}, {1, \"b\", 20}, {3, \"a\", 10}, {9, \"b\", 20}, {12, \"a\", 10}, {12, \"c\", 5}}, 10)", "45", func() any {
		return total([]event{{0, "a", 10}, {1, "b", 20}, {3, "a", 10}, {9, "b", 20}, {12, "a", 10}, {12, "c", 5}}, 10)
	})
	bbCheck("total([]event{{0, \"a\", 10}, {1, \"b\", 20}, {3, \"a\", 10}, {9, \"b\", 20}, {12, \"a\", 10}, {12, \"c\", 5}}, 20)", "35", func() any {
		return total([]event{{0, "a", 10}, {1, "b", 20}, {3, "a", 10}, {9, "b", 20}, {12, "a", 10}, {12, "c", 5}}, 20)
	})
	bbCheck("total(nil, 5)", "0", func() any {
		return total(nil, 5)
	})
}

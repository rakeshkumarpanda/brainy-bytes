// 1.5 The design interview method
// Assignment: The state of a parcel. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-state.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type Scan struct {
	EventID   string
	ScannedAt int
	Status    string
}

// The result is a list of two values, the number of scans and the status, such as []any{3, "done"}.
func state(scans []Scan) []any {
	if len(scans) == 0 {
		return []any{0, nil}
	}
	seen := map[string]bool{}
	latest := scans[0]
	for _, scan := range scans {
		seen[scan.EventID] = true // a map keeps every id once
		if scan.ScannedAt > latest.ScannedAt {
			latest = scan
		}
	}
	return []any{len(seen), latest.Status}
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
	bbCheck("state([]Scan{{\"a\", 1, \"in\"}, {\"b\", 5, \"done\"}, {\"c\", 3, \"moving\"}})", "[3,\"done\"]", func() any {
		return state([]Scan{{"a", 1, "in"}, {"b", 5, "done"}, {"c", 3, "moving"}})
	})
	bbCheck("state([]Scan{{\"a\", 1, \"in\"}, {\"a\", 1, \"in\"}})", "[1,\"in\"]", func() any {
		return state([]Scan{{"a", 1, "in"}, {"a", 1, "in"}})
	})
	bbCheck("state([]Scan{})", "[0,null]", func() any {
		return state([]Scan{})
	})
	bbCheck("state([]Scan{{\"z\", 9, \"done\"}, {\"y\", 2, \"in\"}, {\"z\", 9, \"done\"}})", "[2,\"done\"]", func() any {
		return state([]Scan{{"z", 9, "done"}, {"y", 2, "in"}, {"z", 9, "done"}})
	})
}

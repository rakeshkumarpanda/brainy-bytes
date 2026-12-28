// 8.16 Mock interviews and the final exam
// Assignment: Close the month. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-month.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type report struct {
	id, customer       string
	month, calls, late int
}

// bills returns rows of customer, month of the bill and sum of calls.
func bills(reports []report, wait int) [][]any {
	// your code here
	return [][]any{{"?", 0, 0}}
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
	bbCheck("bills([]report{{\"a\", \"Kaya\", 3, 500, 0}, {\"a\", \"Kaya\", 3, 500, 1}, {\"b\", \"Kaya\", 3, 200, 9}}, 3)", "[[\"Kaya\",3,500],[\"Kaya\",4,200]]", func() any {
		return bills([]report{{"a", "Kaya", 3, 500, 0}, {"a", "Kaya", 3, 500, 1}, {"b", "Kaya", 3, 200, 9}}, 3)
	})
	bbCheck("bills([]report{{\"a\", \"Kaya\", 3, 500, 2}, {\"b\", \"Ortiz\", 3, 100, 0}, {\"c\", \"Kaya\", 4, 50, 0}}, 3)", "[[\"Kaya\",3,500],[\"Kaya\",4,50],[\"Ortiz\",3,100]]", func() any {
		return bills([]report{{"a", "Kaya", 3, 500, 2}, {"b", "Ortiz", 3, 100, 0}, {"c", "Kaya", 4, 50, 0}}, 3)
	})
	bbCheck("bills([]report{{\"a\", \"Kaya\", 3, 500, 5}, {\"b\", \"Kaya\", 4, 70, 0}}, 0)", "[[\"Kaya\",4,570]]", func() any {
		return bills([]report{{"a", "Kaya", 3, 500, 5}, {"b", "Kaya", 4, 70, 0}}, 0)
	})
	bbCheck("bills(nil, 3)", "[]", func() any {
		return bills(nil, 3)
	})
}

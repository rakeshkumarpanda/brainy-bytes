// 8.16 Mock interviews and the final exam
// Assignment: Close the month. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-month.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"cmp"
	"slices"
)

type report struct {
	id, customer       string
	month, calls, late int
}

type key struct {
	customer string
	month    int
}

// bills returns rows of customer, month of the bill and sum of calls.
func bills(reports []report, wait int) [][]any {
	seen := map[string]bool{}
	sums := map[key]int{}
	for _, r := range reports {
		if seen[r.id] {
			continue
		}
		seen[r.id] = true
		month := r.month
		if r.late > wait {
			month++
		}
		sums[key{r.customer, month}] += r.calls
	}
	var keys []key
	for k := range sums {
		keys = append(keys, k)
	}
	slices.SortFunc(keys, func(a, b key) int {
		return cmp.Or(cmp.Compare(a.customer, b.customer), cmp.Compare(a.month, b.month))
	})
	rows := [][]any{}
	for _, k := range keys {
		rows = append(rows, []any{k.customer, k.month, sums[k]})
	}
	return rows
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

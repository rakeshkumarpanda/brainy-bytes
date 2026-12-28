// 1.4 Requirements, availability and scalability
// Assignment: What is left of the error budget. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-budgetfn.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "math"

type Day struct{ Total, Bad int }

func budgetLeft(slo float64, days []Day) float64 {
	total, bad := 0, 0
	for _, day := range days {
		total += day.Total
		bad += day.Bad
	}
	if total == 0 {
		return 1
	}
	budget := (1 - slo) * float64(total)
	return math.Round((budget-float64(bad))/budget*1000) / 1000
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
	bbCheck("budgetLeft(0.999, []Day{{1000000, 300}, {1000000, 200}})", "0.75", func() any {
		return budgetLeft(0.999, []Day{{1000000, 300}, {1000000, 200}})
	})
	bbCheck("budgetLeft(0.999, []Day{{1000, 3}})", "-2", func() any {
		return budgetLeft(0.999, []Day{{1000, 3}})
	})
	bbCheck("budgetLeft(0.99, []Day{{500, 0}, {500, 5}})", "0.5", func() any {
		return budgetLeft(0.99, []Day{{500, 0}, {500, 5}})
	})
	bbCheck("budgetLeft(0.999, []Day{})", "1", func() any {
		return budgetLeft(0.999, []Day{})
	})
}

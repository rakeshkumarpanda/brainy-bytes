// 7.3 Changing code and settings safely
// Assignment: Judge the canary. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-judge.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "math"

type counts struct{ requests, errors float64 }

func judge(canary, control counts, enough float64) string {
	if canary.requests < enough {
		return "wait"
	}
	expected := canary.requests * control.errors / control.requests
	limit := max(expected+3*math.Sqrt(expected), expected+2) // both limits must be passed
	if canary.errors > limit {
		return "back"
	}
	return "go on"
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
	bbCheck("judge(counts{100, 9}, counts{2000, 10}, 500)", "\"wait\"", func() any {
		return judge(counts{100, 9}, counts{2000, 10}, 500)
	})
	bbCheck("judge(counts{1800, 20}, counts{34200, 171}, 500)", "\"back\"", func() any {
		return judge(counts{1800, 20}, counts{34200, 171}, 500)
	})
	bbCheck("judge(counts{1800, 15}, counts{34200, 171}, 500)", "\"go on\"", func() any {
		return judge(counts{1800, 15}, counts{34200, 171}, 500)
	})
	bbCheck("judge(counts{1000, 2}, counts{20000, 0}, 500)", "\"go on\"", func() any {
		return judge(counts{1000, 2}, counts{20000, 0}, 500)
	})
	bbCheck("judge(counts{1000, 3}, counts{20000, 0}, 500)", "\"back\"", func() any {
		return judge(counts{1000, 3}, counts{20000, 0}, 500)
	})
}

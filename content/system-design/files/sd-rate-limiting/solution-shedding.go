// 2.6 Rate limiting and load shedding
// Assignment: Refuse the least important first. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-shedding.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "sort"

type Request struct{ Class, Cost int }

func shed(requests []Request, capacity int) []int {
	order := make([]int, len(requests))
	for i := range order {
		order[i] = i
	}
	sort.SliceStable(order, func(a, b int) bool {
		return requests[order[a]].Class < requests[order[b]].Class
	})
	taken := []int{}
	for _, i := range order {
		if cost := requests[i].Cost; cost <= capacity {
			capacity -= cost
			taken = append(taken, i)
		}
	}
	sort.Ints(taken)
	return taken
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
	bbCheck("shed([]Request{{1, 1}, {0, 1}, {2, 1}, {0, 1}}, 3)", "[0,1,3]", func() any {
		return shed([]Request{{1, 1}, {0, 1}, {2, 1}, {0, 1}}, 3)
	})
	bbCheck("shed([]Request{{2, 5}, {1, 5}, {0, 5}}, 10)", "[1,2]", func() any {
		return shed([]Request{{2, 5}, {1, 5}, {0, 5}}, 10)
	})
	bbCheck("shed([]Request{{0, 8}, {0, 5}, {1, 2}}, 10)", "[0,2]", func() any {
		return shed([]Request{{0, 8}, {0, 5}, {1, 2}}, 10)
	})
	bbCheck("shed([]Request{{0, 1}}, 0)", "[]", func() any {
		return shed([]Request{{0, 1}}, 0)
	})
	bbCheck("shed([]Request{}, 5)", "[]", func() any {
		return shed([]Request{}, 5)
	})
}

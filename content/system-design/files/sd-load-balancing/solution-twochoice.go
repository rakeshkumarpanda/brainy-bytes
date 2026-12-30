// 2.1 Load balancers, proxies and gateways
// Assignment: Two choices that also see errors. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-twochoice.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func pick(a, b int, openNow, errors []int, penalty int) int {
	scoreA := openNow[a] + errors[a]*penalty
	scoreB := openNow[b] + errors[b]*penalty
	if scoreA <= scoreB {
		return a
	}
	return b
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
	bbCheck("pick(0, 1, []int{3, 5}, []int{0, 0}, 10)", "0", func() any {
		return pick(0, 1, []int{3, 5}, []int{0, 0}, 10)
	})
	bbCheck("pick(0, 1, []int{0, 5}, []int{2, 0}, 10)", "1", func() any {
		return pick(0, 1, []int{0, 5}, []int{2, 0}, 10)
	})
	bbCheck("pick(1, 0, []int{4, 4}, []int{0, 0}, 10)", "1", func() any {
		return pick(1, 0, []int{4, 4}, []int{0, 0}, 10)
	})
	bbCheck("pick(2, 0, []int{1, 9, 0}, []int{0, 0, 1}, 0)", "2", func() any {
		return pick(2, 0, []int{1, 9, 0}, []int{0, 0, 1}, 0)
	})
}

// 4.3 Consistency: what readers may expect
// Assignment: Find the reads that came too late. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-stale.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type op struct {
	kind                string // "read" or "write"
	version, start, end int
}

func violations(history []op) []int {
	bad := []int{} // an empty slice and not nil, so the result is [] when nothing is wrong
	// your code here
	return bad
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
	bbCheck("violations([]op{{\"write\", 1, 0, 6}, {\"read\", 1, 2, 4}, {\"read\", 0, 5, 8}})", "[5]", func() any {
		return violations([]op{{"write", 1, 0, 6}, {"read", 1, 2, 4}, {"read", 0, 5, 8}})
	})
	bbCheck("violations([]op{{\"write\", 1, 0, 6}, {\"read\", 1, 2, 4}, {\"read\", 0, 3, 8}})", "[]", func() any {
		return violations([]op{{"write", 1, 0, 6}, {"read", 1, 2, 4}, {"read", 0, 3, 8}})
	})
	bbCheck("violations([]op{{\"write\", 1, 0, 2}, {\"read\", 0, 3, 4}, {\"write\", 2, 5, 9}, {\"read\", 1, 6, 7}})", "[3]", func() any {
		return violations([]op{{"write", 1, 0, 2}, {"read", 0, 3, 4}, {"write", 2, 5, 9}, {"read", 1, 6, 7}})
	})
	bbCheck("violations([]op{{\"read\", 1, 0, 1}, {\"write\", 1, 2, 3}})", "[0]", func() any {
		return violations([]op{{"read", 1, 0, 1}, {"write", 1, 2, 3}})
	})
	bbCheck("violations([]op{{\"write\", 1, 0, 2}, {\"write\", 2, 3, 9}, {\"read\", 2, 4, 5}, {\"read\", 1, 6, 7}, {\"read\", 1, 8, 10}})", "[6,8]", func() any {
		return violations([]op{{"write", 1, 0, 2}, {"write", 2, 3, 9}, {"read", 2, 4, 5}, {"read", 1, 6, 7}, {"read", 1, 8, 10}})
	})
}

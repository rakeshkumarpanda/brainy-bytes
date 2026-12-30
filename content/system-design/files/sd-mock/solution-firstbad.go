// 8.16 Mock interviews and the final exam
// Assignment: The first bad version. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-firstbad.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func firstBad(n int, isBad func(version int) bool) (version, calls int) {
	low, high := 1, n+1
	for low < high {
		middle := (low + high) / 2
		calls++
		if isBad(middle) {
			high = middle
		} else {
			low = middle + 1
		}
	}
	if low > n {
		return 0, calls
	}
	return low, calls
}

// both puts the two results into one list, so that a test can compare them.
func both(a, b int) []int { return []int{a, b} }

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
	bbCheck("both(firstBad(8, func(v int) bool { return v >= 6 }))", "[6,3]", func() any {
		return both(firstBad(8, func(v int) bool { return v >= 6 }))
	})
	bbCheck("both(firstBad(1000, func(v int) bool { return v >= 731 }))", "[731,10]", func() any {
		return both(firstBad(1000, func(v int) bool { return v >= 731 }))
	})
	bbCheck("both(firstBad(8, func(v int) bool { return false }))", "[0,3]", func() any {
		return both(firstBad(8, func(v int) bool { return false }))
	})
	bbCheck("both(firstBad(8, func(v int) bool { return true }))", "[1,4]", func() any {
		return both(firstBad(8, func(v int) bool { return true }))
	})
	bbCheck("both(firstBad(1, func(v int) bool { return true }))", "[1,1]", func() any {
		return both(firstBad(1, func(v int) bool { return true }))
	})
}

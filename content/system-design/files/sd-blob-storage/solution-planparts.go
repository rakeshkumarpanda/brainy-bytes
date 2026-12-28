// 2.4 Object and blob storage
// Assignment: Plan the parts of an upload. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-planparts.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// One missing part is [3]int{number, start, length}. Return an empty list and not nil when nothing is missing.
func plan(size, wanted int, done []int) [][3]int {
	part := max(wanted, 5, (size+9_999)/10_000) // the last one is rounded up
	have := map[int]bool{}
	for _, number := range done {
		have[number] = true
	}
	missing := [][3]int{}
	number := 1
	for start := 0; start < size; start += part {
		if !have[number] {
			missing = append(missing, [3]int{number, start, min(part, size-start)})
		}
		number++
	}
	return missing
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
	bbCheck("plan(22, 10, []int{})", "[[1,0,10],[2,10,10],[3,20,2]]", func() any {
		return plan(22, 10, []int{})
	})
	bbCheck("plan(22, 10, []int{1, 3})", "[[2,10,10]]", func() any {
		return plan(22, 10, []int{1, 3})
	})
	bbCheck("plan(12, 1, []int{})", "[[1,0,5],[2,5,5],[3,10,2]]", func() any {
		return plan(12, 1, []int{})
	})
	bbCheck("plan(200000, 5, func() (done []int) { for n := 2; n <= 10000; n++ { done = append(done, n) }; return done }())", "[[1,0,20]]", func() any {
		return plan(200000, 5, func() (done []int) { for n := 2; n <= 10000; n++ { done = append(done, n) }; return done }())
	})
	bbCheck("plan(10, 5, []int{1, 2})", "[]", func() any {
		return plan(10, 5, []int{1, 2})
	})
}

// 2.6 Rate limiting and load shedding
// Assignment: Write GCRA with a waiting time. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-gcratask.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func gcra(times []int, step, size int) []int {
	// your code here. Begin with waits := []int{}, because nil is not an empty list in JSON
	return []int{-1}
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
	bbCheck("gcra([]int{0, 0, 0, 0, 0, 1000, 2000}, 2000, 4)", "[0,0,0,0,2000,1000,0]", func() any {
		return gcra([]int{0, 0, 0, 0, 0, 1000, 2000}, 2000, 4)
	})
	bbCheck("gcra([]int{0, 100, 200}, 200, 1)", "[0,100,0]", func() any {
		return gcra([]int{0, 100, 200}, 200, 1)
	})
	bbCheck("gcra([]int{0, 0, 0}, 200, 2)", "[0,0,200]", func() any {
		return gcra([]int{0, 0, 0}, 200, 2)
	})
	bbCheck("gcra([]int{}, 200, 2)", "[]", func() any {
		return gcra([]int{}, 200, 2)
	})
	bbCheck("gcra([]int{5000, 5000, 9000}, 1000, 1)", "[0,1000,0]", func() any {
		return gcra([]int{5000, 5000, 9000}, 1000, 1)
	})
}

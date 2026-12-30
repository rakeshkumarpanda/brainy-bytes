// 7.6 Containers and Kubernetes from zero
// Assignment: One step of a rolling update. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-roll.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func nextStep(wanted, surge, missing, old, newReady, newStarting int) (stop, start int) {
	// your code here
	return 0, 0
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
	bbCheck("both(nextStep(4, 1, 0, 4, 0, 0))", "[0,1]", func() any {
		return both(nextStep(4, 1, 0, 4, 0, 0))
	})
	bbCheck("both(nextStep(4, 1, 0, 4, 0, 1))", "[0,0]", func() any {
		return both(nextStep(4, 1, 0, 4, 0, 1))
	})
	bbCheck("both(nextStep(4, 1, 0, 4, 1, 0))", "[1,1]", func() any {
		return both(nextStep(4, 1, 0, 4, 1, 0))
	})
	bbCheck("both(nextStep(4, 0, 1, 4, 0, 0))", "[1,1]", func() any {
		return both(nextStep(4, 0, 1, 4, 0, 0))
	})
	bbCheck("both(nextStep(4, 1, 0, 1, 4, 0))", "[1,0]", func() any {
		return both(nextStep(4, 1, 0, 1, 4, 0))
	})
}

// 1.4 Requirements, availability and scalability
// Assignment: Availability of a chain with copies. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-chainfn.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type Part struct {
	A      float64
	Copies int
}

func chain(parts []Part) float64 {
	// your code here. math.Round(x*1e6)/1e6 leaves 6 decimals
	return 0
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
	bbCheck("chain([]Part{{0.999, 1}, {0.999, 1}, {0.999, 1}})", "0.997003", func() any {
		return chain([]Part{{0.999, 1}, {0.999, 1}, {0.999, 1}})
	})
	bbCheck("chain([]Part{{0.99, 2}})", "0.9999", func() any {
		return chain([]Part{{0.99, 2}})
	})
	bbCheck("chain([]Part{{0.999, 2}, {0.9, 1}})", "0.899999", func() any {
		return chain([]Part{{0.999, 2}, {0.9, 1}})
	})
	bbCheck("chain([]Part{})", "1", func() any {
		return chain([]Part{})
	})
}

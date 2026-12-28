// 1.1 What happens when you open a link
// Assignment: Add up the time of one request. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-reqtime.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func requestTime(rtt float64, dnsCached, reuse, cacheHit bool) float64 {
	// your code here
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
	bbCheck("requestTime(40, false, false, false)", "197", func() any {
		return requestTime(40, false, false, false)
	})
	bbCheck("requestTime(40, true, true, true)", "47", func() any {
		return requestTime(40, true, true, true)
	})
	bbCheck("requestTime(100, true, false, true)", "307", func() any {
		return requestTime(100, true, false, true)
	})
	bbCheck("requestTime(10, false, true, false)", "57", func() any {
		return requestTime(10, false, true, false)
	})
}

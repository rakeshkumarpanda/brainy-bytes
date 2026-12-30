// 1.3 Latency numbers, percentiles and estimation
// Assignment: Nearest rank percentile. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-pctfn.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func percentile(values []int, p int) int {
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
	bbCheck("percentile([]int{12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 50)", "13", func() any {
		return percentile([]int{12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 50)
	})
	bbCheck("percentile([]int{12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 95)", "480", func() any {
		return percentile([]int{12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 95)
	})
	bbCheck("percentile([]int{5, 1, 3}, 99)", "5", func() any {
		return percentile([]int{5, 1, 3}, 99)
	})
	bbCheck("percentile([]int{7, 9}, 0)", "7", func() any {
		return percentile([]int{7, 9}, 0)
	})
}

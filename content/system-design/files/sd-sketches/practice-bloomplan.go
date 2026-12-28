// 3.8 Sketches: Bloom, count-min and HyperLogLog
// Assignment: Size a Bloom filter. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-bloomplan.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// Plan returns the number of bits and the number of hash functions.
func Plan(keys int, share float64) [2]int {
	// your code here
	return [2]int{0, 0}
}

func Alarms(m, k, keys int) float64 {
	// your code here
	return 0
}

func TooFull(m, k, keys int, limit float64) int {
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
	bbCheck("Plan(1000, 0.01)", "[9586,7]", func() any {
		return Plan(1000, 0.01)
	})
	bbCheck("Plan(1000, 0.9)[1]", "1", func() any {
		return Plan(1000, 0.9)[1]
	})
	bbCheck("Alarms(10000, 7, 1000)", "0.0082", func() any {
		return Alarms(10000, 7, 1000)
	})
	bbCheck("Alarms(16, 2, 3)", "0.0978", func() any {
		return Alarms(16, 2, 3)
	})
	bbCheck("TooFull(9586, 7, 1000, 0.1)", "2000", func() any {
		return TooFull(9586, 7, 1000, 0.1)
	})
	bbCheck("TooFull(9586, 7, 1000, 0.5)", "4000", func() any {
		return TooFull(9586, 7, 1000, 0.5)
	})
}

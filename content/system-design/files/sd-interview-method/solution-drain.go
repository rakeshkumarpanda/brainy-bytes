// 1.5 The design interview method
// Assignment: How long until the queue is empty. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-drain.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "math"

// The result is a number, or nil when the queue never gets empty.
func drain(burstRate, burstSeconds, normalRate, workerRate int) any {
	backlog := max(0, (burstRate-workerRate)*burstSeconds)
	if backlog == 0 {
		return 0.0
	}
	spare := workerRate - normalRate // what is left to empty the queue
	if spare <= 0 {
		return nil
	}
	return math.Round(10*float64(backlog)/float64(spare)) / 10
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
	bbCheck("drain(20000, 60, 4000, 6000)", "420", func() any {
		return drain(20000, 60, 4000, 6000)
	})
	bbCheck("drain(20000, 60, 4000, 4000)", "null", func() any {
		return drain(20000, 60, 4000, 4000)
	})
	bbCheck("drain(3000, 60, 1000, 5000)", "0", func() any {
		return drain(3000, 60, 1000, 5000)
	})
	bbCheck("drain(20000, 60, 4000, 10000)", "100", func() any {
		return drain(20000, 60, 4000, 10000)
	})
}

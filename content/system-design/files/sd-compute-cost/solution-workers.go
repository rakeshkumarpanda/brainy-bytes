// 7.7 Compute, autoscaling and cost
// Assignment: How many workers does the queue need. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-workers.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "math"

func workers(waiting int, jobSeconds, maxWait float64, now, lowest, highest int) int {
	wanted := int(math.Ceil(float64(waiting) * jobSeconds / maxWait))
	if wanted < now {
		wanted = now - 1
	}
	return max(lowest, min(highest, wanted))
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
	bbCheck("workers(1500, 0.1, 10, 10, 2, 50)", "15", func() any {
		return workers(1500, 0.1, 10, 10, 2, 50)
	})
	bbCheck("workers(0, 0.1, 10, 10, 2, 50)", "9", func() any {
		return workers(0, 0.1, 10, 10, 2, 50)
	})
	bbCheck("workers(90000, 0.1, 10, 10, 2, 50)", "50", func() any {
		return workers(90000, 0.1, 10, 10, 2, 50)
	})
	bbCheck("workers(0, 0.1, 10, 2, 2, 50)", "2", func() any {
		return workers(0, 0.1, 10, 2, 2, 50)
	})
	bbCheck("workers(101, 1, 10, 3, 2, 50)", "11", func() any {
		return workers(101, 1, 10, 3, 2, 50)
	})
}

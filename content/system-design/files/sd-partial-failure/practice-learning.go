// 4.1 The trouble with distributed systems
// Assignment: A detector that learns. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-learning.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func SuspectAfter(gaps []float64, k, floor float64) float64 {
	// your code here
	return 0
}

func Alarms(arrivals []float64, k, floor float64, window int) []float64 {
	// your code here
	return []float64{}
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
	bbCheck("SuspectAfter([]float64{1000, 1000, 1000}, 4, 50)", "1200", func() any {
		return SuspectAfter([]float64{1000, 1000, 1000}, 4, 50)
	})
	bbCheck("SuspectAfter([]float64{900, 1100, 900, 1100}, 3, 50)", "1300", func() any {
		return SuspectAfter([]float64{900, 1100, 900, 1100}, 3, 50)
	})
	bbCheck("SuspectAfter([]float64{500}, 2, 0)", "500", func() any {
		return SuspectAfter([]float64{500}, 2, 0)
	})
	bbCheck("Alarms([]float64{0, 100, 200, 300, 400, 600, 700}, 3, 10, 10)", "[600]", func() any {
		return Alarms([]float64{0, 100, 200, 300, 400, 600, 700}, 3, 10, 10)
	})
	bbCheck("Alarms([]float64{0, 100, 200, 300, 600, 900, 1200}, 3, 10, 3)", "[600]", func() any {
		return Alarms([]float64{0, 100, 200, 300, 600, 900, 1200}, 3, 10, 3)
	})
	bbCheck("Alarms([]float64{0, 100, 500}, 1, 1, 5)", "[]", func() any {
		return Alarms([]float64{0, 100, 500}, 1, 1, 5)
	})
}

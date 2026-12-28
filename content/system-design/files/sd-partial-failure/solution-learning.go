// 4.1 The trouble with distributed systems
// Assignment: A detector that learns. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-learning.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "math"

func average(values []float64) float64 {
	sum := 0.0
	for _, v := range values {
		sum += v
	}
	return sum / float64(len(values))
}

func SuspectAfter(gaps []float64, k, floor float64) float64 {
	mean := average(gaps)
	squares := make([]float64, len(gaps))
	for i, g := range gaps {
		squares[i] = (g - mean) * (g - mean)
	}
	spread := math.Sqrt(average(squares))
	return math.Round(mean + k*max(spread, floor))
}

func Alarms(arrivals []float64, k, floor float64, window int) []float64 {
	gaps, found := []float64{}, []float64{}
	for i := 1; i < len(arrivals); i++ {
		gap := arrivals[i] - arrivals[i-1]
		last := gaps[max(0, len(gaps)-window):]
		if len(gaps) >= 3 && gap > SuspectAfter(last, k, floor) {
			found = append(found, arrivals[i])
		}
		gaps = append(gaps, gap)
	}
	return found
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

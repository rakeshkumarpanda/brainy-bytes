// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Assignment: Join what many servers report. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-join.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "math"

type part struct {
	count, sum, largest int
	boxes               [5]int
}

// all puts the three results of join into one list, so that the tests can print them.
func all(average float64, largest, p95 int) []any { return []any{average, largest, p95} }

func join(parts []part) (average float64, largest, p95 int) {
	edges := [5]int{10, 50, 100, 500, 1000}
	var count, sum int
	var boxes [5]int
	for _, p := range parts {
		count += p.count
		sum += p.sum
		largest = max(largest, p.largest)
		for i, n := range p.boxes {
			boxes[i] += n
		}
	}
	box := 0
	for boxes[box]*100 < 95*count {
		box++
	}
	average = math.Round(float64(sum)/float64(count)*10) / 10
	return average, largest, edges[box]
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
	bbCheck("all(join([]part{{900, 36000, 90, [5]int{0, 800, 900, 900, 900}}, {100, 24000, 700, [5]int{0, 0, 0, 90, 100}}}))", "[60,700,500]", func() any {
		return all(join([]part{{900, 36000, 90, [5]int{0, 800, 900, 900, 900}}, {100, 24000, 700, [5]int{0, 0, 0, 90, 100}}}))
	})
	bbCheck("all(join([]part{{10, 50, 9, [5]int{10, 10, 10, 10, 10}}}))", "[5,9,10]", func() any {
		return all(join([]part{{10, 50, 9, [5]int{10, 10, 10, 10, 10}}}))
	})
	bbCheck("all(join([]part{{0, 0, 0, [5]int{0, 0, 0, 0, 0}}, {4, 1000, 400, [5]int{0, 1, 2, 4, 4}}}))", "[250,400,500]", func() any {
		return all(join([]part{{0, 0, 0, [5]int{0, 0, 0, 0, 0}}, {4, 1000, 400, [5]int{0, 1, 2, 4, 4}}}))
	})
}

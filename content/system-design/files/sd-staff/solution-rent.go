// 8.15 Staff level design
// Assignment: From which month on is building cheaper. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-rent.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "math"

func wins(build, care, fee, growth float64, months int) int {
	built, rented := build, 0.0
	for month := 1; month <= months; month++ {
		built += care
		rented += fee * math.Pow(1+growth/100, float64((month-1)/12))
		if built < rented {
			return month
		}
	}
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
	bbCheck("wins(120000, 2000, 7000, 0, 60)", "25", func() any {
		return wins(120000, 2000, 7000, 0, 60)
	})
	bbCheck("wins(162000, 4500, 4000, 50, 60)", "47", func() any {
		return wins(162000, 4500, 4000, 50, 60)
	})
	bbCheck("wins(162000, 4500, 4000, 0, 60)", "0", func() any {
		return wins(162000, 4500, 4000, 0, 60)
	})
	bbCheck("wins(1000, 0, 2000, 10, 12)", "1", func() any {
		return wins(1000, 0, 2000, 10, 12)
	})
}

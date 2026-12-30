// 8.14 The low level design round
// Assignment: Which floors does the lift visit?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-liftway.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

func visits(floor int, calls []int) []any {
	waiting := slices.Clone(calls)
	slices.Sort(waiting)
	waiting = slices.Compact(waiting) // each floor once
	order, below, above := []int{}, []int{}, []int{}
	for _, f := range waiting {
		if f < floor {
			below = append(below, f)
		} else if f > floor {
			above = append(above, f)
		} else {
			order = append(order, f)
		}
	}
	slices.Reverse(below) // the lower part is visited from high to low
	if len(below) > 0 && (len(above) == 0 || floor-below[0] <= above[0]-floor) {
		order = append(append(order, below...), above...)
	} else {
		order = append(append(order, above...), below...)
	}
	way, at := 0, floor
	for _, f := range order {
		way += max(f-at, at-f)
		at = f
	}
	return []any{order, way}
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
	bbCheck("visits(3, []int{5, 2, 8, 1})", "[[2,1,5,8],9]", func() any {
		return visits(3, []int{5, 2, 8, 1})
	})
	bbCheck("visits(4, []int{7, 1, 5})", "[[5,7,1],9]", func() any {
		return visits(4, []int{7, 1, 5})
	})
	bbCheck("visits(5, []int{6, 4, 5, 6})", "[[5,4,6],3]", func() any {
		return visits(5, []int{6, 4, 5, 6})
	})
	bbCheck("visits(2, nil)", "[[],0]", func() any {
		return visits(2, nil)
	})
}

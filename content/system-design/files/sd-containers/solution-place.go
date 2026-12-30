// 7.6 Containers and Kubernetes from zero
// Assignment: A scheduler in ten lines. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-place.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

// place returns the number of a machine for each pod, and nil for a pod without a place.
func place(nodes, pods []int) []any {
	free := slices.Clone(nodes)
	result := []any{}
	for _, need := range pods {
		best := -1
		for i := range free {
			if best < 0 || free[i] > free[best] { // the first of equal machines stays the best
				best = i
			}
		}
		if best < 0 || free[best] < need {
			result = append(result, nil)
			continue
		}
		free[best] -= need
		result = append(result, best)
	}
	return result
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
	bbCheck("place([]int{4000, 4000}, []int{1000, 1000, 3000, 3000})", "[0,1,0,1]", func() any {
		return place([]int{4000, 4000}, []int{1000, 1000, 3000, 3000})
	})
	bbCheck("place([]int{4000, 4000, 4000}, []int{1000, 1500, 1000, 1000, 1500, 1000, 3000})", "[0,1,2,0,2,1,null]", func() any {
		return place([]int{4000, 4000, 4000}, []int{1000, 1500, 1000, 1000, 1500, 1000, 3000})
	})
	bbCheck("place(nil, []int{100})", "[null]", func() any {
		return place(nil, []int{100})
	})
	bbCheck("place([]int{500}, []int{500, 1})", "[0,null]", func() any {
		return place([]int{500}, []int{500, 1})
	})
}

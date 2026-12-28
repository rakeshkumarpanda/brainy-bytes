// 6.5 Multi-tenancy: many customers on one system
// Assignment: Fair turns with weights. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-turns.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "sort"

func serve(jobs map[string][]int, weight map[string]int, n int) []int {
	left, names := map[string][]int{}, []string{}
	for tenant, line := range jobs {
		left[tenant] = line // only the copy of the slice header changes, so jobs stays as it is
		names = append(names, tenant)
	}
	sort.Strings(names)
	out := []int{}
	for more := true; more; {
		more = false
		for _, tenant := range names {
			turns, known := weight[tenant]
			if !known {
				turns = 1
			}
			take := min(turns, len(left[tenant]), n-len(out))
			out = append(out, left[tenant][:take]...)
			left[tenant] = left[tenant][take:]
			more = more || take > 0
		}
	}
	return out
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
	bbCheck("serve(map[string][]int{\"w\": {1, 2, 3, 4, 5}, \"a\": {10}, \"b\": {20, 21}}, map[string]int{}, 99)", "[10,20,1,21,2,3,4,5]", func() any {
		return serve(map[string][]int{"w": {1, 2, 3, 4, 5}, "a": {10}, "b": {20, 21}}, map[string]int{}, 99)
	})
	bbCheck("serve(map[string][]int{\"w\": {1, 2, 3, 4, 5}, \"a\": {10, 11}}, map[string]int{\"w\": 3}, 99)", "[10,1,2,3,11,4,5]", func() any {
		return serve(map[string][]int{"w": {1, 2, 3, 4, 5}, "a": {10, 11}}, map[string]int{"w": 3}, 99)
	})
	bbCheck("serve(map[string][]int{\"w\": {1, 2, 3, 4, 5}, \"a\": {10, 11}}, map[string]int{\"w\": 3}, 4)", "[10,1,2,3]", func() any {
		return serve(map[string][]int{"w": {1, 2, 3, 4, 5}, "a": {10, 11}}, map[string]int{"w": 3}, 4)
	})
	bbCheck("serve(map[string][]int{\"a\": {}, \"b\": {7}}, map[string]int{}, 5)", "[7]", func() any {
		return serve(map[string][]int{"a": {}, "b": {7}}, map[string]int{}, 5)
	})
	bbCheck("serve(map[string][]int{}, map[string]int{}, 5)", "[]", func() any {
		return serve(map[string][]int{}, map[string]int{}, 5)
	})
	bbCheck("serve(map[string][]int{\"a\": {1, 2}}, map[string]int{}, 0)", "[]", func() any {
		return serve(map[string][]int{"a": {1, 2}}, map[string]int{}, 0)
	})
}

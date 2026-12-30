// 5.1 Logs, Kafka and brokers
// Assignment: Deal out the partitions, and move as few as possible. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-assign.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type plan map[string][]int // member -> its partitions

func rebalance(old plan, members []string, partitions int) plan {
	result := plan{}
	// your code here
	for _, m := range members {
		result[m] = []int{} // an empty slice and not nil, so it is printed as []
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
	bbCheck("rebalance(plan{}, []string{\"a\"}, 4)", "{\"a\":[0,1,2,3]}", func() any {
		return rebalance(plan{}, []string{"a"}, 4)
	})
	bbCheck("rebalance(plan{\"a\": {0, 1, 2, 3}}, []string{\"a\", \"b\"}, 4)", "{\"a\":[0,1],\"b\":[2,3]}", func() any {
		return rebalance(plan{"a": {0, 1, 2, 3}}, []string{"a", "b"}, 4)
	})
	bbCheck("rebalance(plan{\"a\": {0, 1}, \"b\": {2, 3}}, []string{\"b\"}, 4)", "{\"b\":[0,1,2,3]}", func() any {
		return rebalance(plan{"a": {0, 1}, "b": {2, 3}}, []string{"b"}, 4)
	})
	bbCheck("rebalance(plan{\"a\": {0, 1}, \"b\": {2, 3}}, []string{\"a\", \"b\", \"c\"}, 4)", "{\"a\":[0,1],\"b\":[2],\"c\":[3]}", func() any {
		return rebalance(plan{"a": {0, 1}, "b": {2, 3}}, []string{"a", "b", "c"}, 4)
	})
	bbCheck("rebalance(plan{\"a\": {0}, \"b\": {1}}, []string{\"a\", \"b\", \"c\"}, 2)", "{\"a\":[0],\"b\":[1],\"c\":[]}", func() any {
		return rebalance(plan{"a": {0}, "b": {1}}, []string{"a", "b", "c"}, 2)
	})
	bbCheck("rebalance(plan{\"a\": {0, 3}, \"b\": {1, 4}, \"c\": {2, 5}}, []string{\"a\", \"c\"}, 6)", "{\"a\":[0,1,3],\"c\":[2,4,5]}", func() any {
		return rebalance(plan{"a": {0, 3}, "b": {1, 4}, "c": {2, 5}}, []string{"a", "c"}, 6)
	})
}

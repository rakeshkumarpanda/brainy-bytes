// 5.1 Logs, Kafka and brokers
// Assignment: Deal out the partitions, and move as few as possible. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-assign.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

type plan map[string][]int // member -> its partitions

func rebalance(old plan, members []string, partitions int) plan {
	count := map[string]int{}
	for i, m := range members {
		count[m] = partitions / len(members)
		if i < partitions%len(members) {
			count[m]++
		}
	}
	result := plan{}
	taken := make([]bool, partitions)
	for _, m := range members { // first everybody keeps what fits
		mine := append([]int{}, old[m]...)
		slices.Sort(mine)
		mine = mine[:min(count[m], len(mine))]
		for _, p := range mine {
			taken[p] = true
		}
		result[m] = mine
	}
	next := 0
	for _, m := range members { // and then the free ones are dealt out
		for len(result[m]) < count[m] {
			for taken[next] {
				next++
			}
			result[m] = append(result[m], next)
			taken[next] = true
		}
		slices.Sort(result[m])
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

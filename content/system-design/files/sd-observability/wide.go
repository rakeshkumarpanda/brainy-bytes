// 7.1 Observability: seeing inside a running system
// Program "wide" in Go, from the Brainy Bytes System Design subject.
// Run it with go run wide.go.

// The same eight requests, once as sentences and once as events with fields.
package main

import (
	"fmt"
	"slices"
	"strings"
)

var sentences = []string{
	"order 71 done", "order 72 done", "could not finish order 73", "order 74 done",
	"ERROR order 75", "order 76 done", "order 77 done", "payment refused for 78",
}

type event struct {
	order, status, ms       int
	version, country, trace string
}

var events = []event{
	{71, 200, 80, "v41", "DE", "a1"}, {72, 200, 95, "v41", "IN", "b7"}, {73, 500, 31, "v42", "IN", "c2"},
	{74, 200, 88, "v41", "US", "d9"}, {75, 500, 29, "v42", "DE", "e4"}, {76, 200, 90, "v41", "IN", "f0"},
	{77, 200, 85, "v42", "US", "a8"}, {78, 500, 33, "v42", "IN", "b3"},
}

func bad(e event) bool { return e.status >= 500 }

func failuresBy(name string, field func(event) string) {
	fmt.Println("failures by", name)
	failed, all := map[string]int{}, map[string]int{}
	var values []string
	for _, e := range events {
		value := field(e)
		if all[value] == 0 {
			values = append(values, value)
		}
		all[value]++
		if bad(e) {
			failed[value]++
		}
	}
	slices.Sort(values)
	for _, value := range values {
		fmt.Printf("  %s: %d of %d\n", value, failed[value], all[value])
	}
}

func main() {
	found := 0
	for _, s := range sentences {
		if strings.Contains(strings.ToLower(s), "error") {
			found++
		}
	}
	fmt.Println("sentences with the word error:", found)

	var traces []string
	for _, e := range events {
		if bad(e) {
			traces = append(traces, e.trace)
		}
	}
	fmt.Println("events with status 500       :", len(traces))

	failuresBy("version", func(e event) string { return e.version })
	failuresBy("country", func(e event) string { return e.country })
	fmt.Println("traces to open: [" + strings.Join(traces, ", ") + "]")
}

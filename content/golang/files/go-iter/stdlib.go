package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
)

func main() {
	prices := map[string]int{"tea": 20, "coffee": 35, "juice": 50}
	for _, k := range slices.Sorted(maps.Keys(prices)) {
		fmt.Println(k, prices[k])
	}

	for i, v := range slices.All([]string{"a", "b"}) {
		fmt.Print(i, v, " ")
	}
	fmt.Println()

	text := "line one\nline two\nline three\n"
	n := 0
	for line := range strings.Lines(text) {
		n++
		fmt.Print(n, ": ", line)
	}

	parts := slices.Collect(strings.SplitSeq("a,b,c", ","))
	fmt.Println(len(parts), parts)
}

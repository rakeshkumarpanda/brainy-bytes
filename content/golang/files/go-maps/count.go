package main

import (
	"fmt"
	"slices"
	"strings"
)

func main() {
	text := "the cat and the dog and the bird"
	count := map[string]int{}
	for _, w := range strings.Fields(text) {
		count[w]++
	}

	words := make([]string, 0, len(count))
	for w := range count {
		words = append(words, w)
	}
	slices.Sort(words)
	for _, w := range words {
		fmt.Println(w, count[w])
	}
}

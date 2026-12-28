// 8.12 Design an LLM gateway and the path to the GPU
// Program "alike" in Go, from the Brainy Bytes System Design subject.
// Run it with go run alike.go.

// A cache that also answers questions which only look alike. The vectors are word counts, a real one uses a model for them.
package main

import (
	"fmt"
	"math"
	"strings"
)

func count(text string) map[string]int {
	words := map[string]int{}
	for _, word := range strings.Fields(strings.ToLower(text)) {
		words[word]++
	}
	return words
}

func size(words map[string]int) float64 {
	sum := 0
	for _, n := range words {
		sum += n * n
	}
	return math.Sqrt(float64(sum))
}

// alike gives 1 for the same words and 0 for nothing in common.
func alike(a, b string) float64 {
	x, y := count(a), count(b)
	both := 0
	for word, n := range x {
		both += n * y[word]
	}
	return float64(both) / (size(x) * size(y))
}

func main() {
	stored := "how can i cancel my order from monday"
	for _, asked := range []string{
		"how can i cancel my order from monday",
		"how can i cancel the order from monday",
		"how can i cancel my order from friday",
		"how can i change my order from monday",
		"i want to stop a delivery that i bought",
	} {
		fmt.Printf("%.2f  %s\n", alike(stored, asked), asked)
	}
}

package main

import (
	"fmt"
	"math"
	"strings"
)

func main() {
	times := []float64{0, 0, 0, 0, 1, 1}
	tokens, last := 3.0, 0.0
	var out []string
	for _, t := range times {
		tokens = math.Min(3, tokens+(t-last)*1)
		last = t
		if tokens >= 1 {
			tokens--
			out = append(out, "ok")
		} else {
			out = append(out, "429")
		}
	}
	fmt.Println(strings.Join(out, " "))
}

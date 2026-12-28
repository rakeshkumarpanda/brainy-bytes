package main

import (
	"fmt"
	"strings"
)

func main() {
	times := []float64{0, 0, 0, 0, 1, 1}
	tokens, last := 3.0, 0.0
	var out []string
	for _, t := range times {
		_ = t
		out = append(out, "ok")
	}
	_ = tokens
	_ = last
	fmt.Println(strings.Join(out, " "))
}

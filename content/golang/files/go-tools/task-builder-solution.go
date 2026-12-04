package main

import (
	"fmt"
	"strings"
)

func stars(n int) string {
	var sb strings.Builder
	sb.Grow(n)
	for range n {
		sb.WriteString("*")
	}
	return sb.String()
}

func main() {
	fmt.Println(stars(5))
	fmt.Println("length:", len(stars(1000)))
}

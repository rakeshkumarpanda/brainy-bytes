package main

import (
	"fmt"
	"iter"
	"slices"
)

func Squares(n int) iter.Seq[int] {
	return func(yield func(int) bool) {
	}
}

func main() {
	fmt.Println(slices.Collect(Squares(4)))
}

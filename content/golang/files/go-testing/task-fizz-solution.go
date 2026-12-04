package main

import (
	"fmt"
	"strconv"
)

func FizzBuzz(n int) string {
	switch {
	case n%15 == 0:
		return "FizzBuzz"
	case n%3 == 0:
		return "Fizz"
	case n%5 == 0:
		return "Buzz"
	}
	return strconv.Itoa(n)
}

func main() {
	tests := []struct {
		in   int
		want string
	}{{3, "Fizz"}, {5, "Buzz"}, {15, "FizzBuzz"}, {7, "7"}}
	passed := 0
	for _, tt := range tests {
		if FizzBuzz(tt.in) == tt.want {
			passed++
		}
	}
	fmt.Printf("passed %d of %d\n", passed, len(tests))
}

package main

import "fmt"

func minMax(nums ...int) (int, int) {
	lo, hi := nums[0], nums[0]
	for _, n := range nums[1:] {
		if n < lo {
			lo = n
		}
		if n > hi {
			hi = n
		}
	}
	return lo, hi
}

func main() {
	lo, hi := minMax(4, 9, 2, 7)
	fmt.Println(lo, hi)
}

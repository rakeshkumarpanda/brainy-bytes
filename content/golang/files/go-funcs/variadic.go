package main

import "fmt"

func sum(nums ...int) int {
	total := 0
	for _, n := range nums {
		total += n
	}
	return total
}

func apply(xs []int, f func(int) int) []int {
	out := []int{}
	for _, x := range xs {
		out = append(out, f(x))
	}
	return out
}

func main() {
	fmt.Println(sum(), sum(1, 2), sum(1, 2, 3, 4))
	bills := []int{120, 80, 300}
	fmt.Println("total:", sum(bills...))
	double := func(n int) int { return n * 2 }
	fmt.Println(apply(bills, double))
}

package main

import "fmt"

func gen(nums ...int) <-chan int {
	out := make(chan int)
	go func(out chan<- int) {
		for _, n := range nums {
			out <- n
		}
		close(out)
	}(out)
	return out
}

func square(in <-chan int) <-chan int {
	out := make(chan int)
	go func(out chan<- int) {
		for n := range in {
			out <- n * n
		}
		close(out)
	}(out)
	return out
}

func main() {
	sum := 0
	for v := range square(gen(1, 2, 3, 4)) {
		sum += v
	}
	fmt.Println("sum of squares:", sum)
}

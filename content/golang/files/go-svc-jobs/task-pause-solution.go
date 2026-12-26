package main

import "fmt"

func pause(n int) int { return n * n * n * n }

func main() {
	total := 0
	for n := 1; n <= 3; n++ {
		total += pause(n)
	}
	fmt.Println(pause(1), pause(2), pause(3))
	fmt.Println(total)
}

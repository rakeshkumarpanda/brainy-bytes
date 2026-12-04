package main

import "fmt"

func main() {
	nums := []int{3, 2, 7, 8, 10, 5}
	var evens []int
	for _, n := range nums {
		if n%2 == 0 {
			evens = append(evens, n)
		}
	}
	fmt.Println(evens)
}

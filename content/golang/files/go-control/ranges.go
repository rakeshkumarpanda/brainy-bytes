package main

import "fmt"

func main() {
	fruits := []string{"apple", "banana", "cherry"}
	for i, f := range fruits {
		fmt.Println(i, f)
	}
	for _, n := range []int{4, 7, 10, 13} {
		if n%2 == 0 {
			continue
		}
		fmt.Println("first odd:", n)
		break
	}
outer:
	for r := 0; r < 3; r++ {
		for c := 0; c < 3; c++ {
			if r*c == 2 {
				fmt.Println("found at", r, c)
				break outer
			}
		}
	}
}

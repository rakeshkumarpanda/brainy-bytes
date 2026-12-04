package main

import "fmt"

func squares(n int) []int {
	s := make([]int, 0, n)
	for i := range n {
		s = append(s, i*i)
	}
	return s
}

func main() {
	s := squares(5)
	fmt.Println(s, "cap", cap(s))
}

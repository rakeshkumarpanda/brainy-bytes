package main

import "fmt"

func main() {
	s := make([]int, 0, 1)
	last := cap(s)
	for i := 0; i < 20; i++ {
		s = append(s, i)
		if cap(s) != last {
			fmt.Println("len", len(s), "cap", cap(s))
			last = cap(s)
		}
	}

	a := []int{1, 2, 3}
	b := make([]int, len(a))
	n := copy(b, a)
	b[0] = 100
	fmt.Println(a, b, n)
}

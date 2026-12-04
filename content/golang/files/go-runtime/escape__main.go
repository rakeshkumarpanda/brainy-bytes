package main

import "fmt"

type Point struct{ X, Y int }

func copyOut() Point {
	p := Point{1, 2}
	return p
}

func pointerOut() *Point {
	p := Point{3, 4}
	return &p
}

func sum(n int) int {
	s := make([]int, n)
	t := 0
	for i := range s {
		t += i
	}
	return t
}

func main() {
	a := copyOut()
	b := pointerOut()
	fmt.Println(a.X, b.X, sum(10))
}

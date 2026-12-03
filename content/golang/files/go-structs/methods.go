package main

import "fmt"

type Rect struct {
	W, H float64
}

func (r Rect) Area() float64 {
	return r.W * r.H
}

func (r *Rect) Scale(k float64) {
	r.W *= k
	r.H *= k
}

func NewSquare(side float64) *Rect {
	return &Rect{W: side, H: side}
}

func main() {
	r := Rect{W: 3, H: 2}
	fmt.Println(r.Area())
	r.Scale(2)
	fmt.Println(r, r.Area())

	s := NewSquare(5)
	s.Scale(0.5)
	fmt.Println(s.Area())
}

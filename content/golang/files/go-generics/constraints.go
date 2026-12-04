package main

import "fmt"

type Number interface {
	~int | ~int64 | ~float64
}

type Celsius float64

func Average[T Number](xs []T) T {
	var sum, count T
	for _, x := range xs {
		sum += x
		count++
	}
	return sum / count
}

func IndexOf[T comparable](xs []T, v T) int {
	for i, x := range xs {
		if x == v {
			return i
		}
	}
	return -1
}

func main() {
	week := []Celsius{30, 32, 31, 35}
	fmt.Println(Average(week))
	fmt.Println(IndexOf([]string{"a", "b", "c"}, "c"))
}

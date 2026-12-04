package main

import "fmt"

func add(a, b int) int {
	return a + b
}

func greet(name string) {
	fmt.Println("Hello,", name)
}

func area(w, h float64) float64 {
	return w * h
}

func main() {
	total := add(2, 3)
	fmt.Println("2 + 3 =", total)
	greet("Asha")
	fmt.Println("room area:", area(4, 3.5))
}

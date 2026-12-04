package main

import "fmt"

func stars(n int) string {
	s := ""
	for range n {
		s += "*"
	}
	return s
}

func main() {
	fmt.Println(stars(5))
	fmt.Println("length:", len(stars(100)))
}

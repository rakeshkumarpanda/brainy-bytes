package main

import "fmt"

func tag(field, wire int) int {
	return field<<3 | wire
}

func main() {
	fmt.Println(tag(1, 0), tag(2, 0), tag(15, 0))
}

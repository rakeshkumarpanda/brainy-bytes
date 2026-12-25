package main

import "fmt"

func lockOrder(from, to int) [2]int {
	if to < from {
		return [2]int{to, from}
	}
	return [2]int{from, to}
}

func main() {
	fmt.Println(lockOrder(1, 2), lockOrder(2, 1), lockOrder(7, 3))
}

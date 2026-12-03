package main

import "fmt"

var count = 10

func main() {
	fmt.Println("package count:", count)
	count := 1
	if true {
		count := 2
		fmt.Println("inner block:", count)
	}
	fmt.Println("main's count:", count)
}

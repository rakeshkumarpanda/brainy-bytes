package main

import "fmt"

func main() {
	defer fmt.Println("go")
	for i := 1; i <= 3; i++ {
		defer fmt.Print(i, " ")
	}
}

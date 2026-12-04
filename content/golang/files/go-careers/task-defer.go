package main

import "fmt"

func main() {
	defer fmt.Println("go")
	for i := 3; i >= 1; i-- {
		defer fmt.Print(i, " ")
	}
}

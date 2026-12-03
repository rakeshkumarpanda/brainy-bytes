package main

import "fmt"

func main() {
	ch := make(chan int)
	sum := 0
	_ = ch
	fmt.Println(sum)
}

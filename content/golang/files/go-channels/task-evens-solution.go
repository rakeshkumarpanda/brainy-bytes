package main

import "fmt"

func evens(out chan<- int) {
	for i := 2; i <= 10; i += 2 {
		out <- i
	}
	close(out)
}

func main() {
	ch := make(chan int)
	go evens(ch)
	sum := 0
	for v := range ch {
		sum += v
	}
	fmt.Println(sum)
}

package main

import "fmt"

func produce(n int, out chan<- int) {
	for i := 1; i <= n; i++ {
		out <- i * 10
	}
	close(out)
}

func main() {
	plates := make(chan int, 3)
	go produce(5, plates)
	total := 0
	for p := range plates {
		total += p
	}
	fmt.Println("total:", total)

	v, ok := <-plates
	fmt.Println(v, ok)
}

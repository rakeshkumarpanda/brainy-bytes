package main

import (
	"fmt"
	"time"
)

func server(name string, delay time.Duration, out chan<- string) {
	time.Sleep(delay)
	out <- name
}

func main() {
	a := make(chan string, 1)
	b := make(chan string, 1)
	go server("mirror-1", 30*time.Millisecond, a)
	go server("mirror-2", 10*time.Millisecond, b)

	select {
	case name := <-a:
		fmt.Println("fastest:", name)
	case name := <-b:
		fmt.Println("fastest:", name)
	}
}

package main

import (
	"fmt"
	"runtime"
	"time"
)

func fetchLeaky(out chan int) {
	time.Sleep(5 * time.Millisecond)
	out <- 42
}

func fetchSafe(out chan int) {
	time.Sleep(5 * time.Millisecond)
	out <- 42
}

func main() {
	before := runtime.NumGoroutine()
	for range 5 {
		go fetchLeaky(make(chan int))
	}
	for range 5 {
		go fetchSafe(make(chan int, 1))
	}
	time.Sleep(30 * time.Millisecond)
	fmt.Println("goroutines left over:", runtime.NumGoroutine()-before)
}

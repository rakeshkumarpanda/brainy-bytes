package main

import (
	"fmt"
	"time"
)

func answer(s string, d time.Duration, out chan<- string) {
	time.Sleep(d)
	out <- s
}

func main() {
	out := make(chan string, 2)
	go answer("slow", 40*time.Millisecond, out)
	go answer("fast", 10*time.Millisecond, out)
	select {
	case s := <-out:
		fmt.Println(s)
	case <-time.After(time.Second):
		fmt.Println("timeout")
	}
}

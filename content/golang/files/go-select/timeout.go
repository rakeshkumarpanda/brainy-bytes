package main

import (
	"fmt"
	"time"
)

func slowQuery(out chan<- string) {
	time.Sleep(50 * time.Millisecond)
	out <- "rows"
}

func main() {
	res := make(chan string, 1)
	go slowQuery(res)
	select {
	case r := <-res:
		fmt.Println("got", r)
	case <-time.After(20 * time.Millisecond):
		fmt.Println("timed out after 20ms")
	}

	queue := make(chan int, 2)
	dropped := 0
	for i := 1; i <= 5; i++ {
		select {
		case queue <- i:
		default:
			dropped++
		}
	}
	fmt.Println("queued", len(queue), "dropped", dropped)
}

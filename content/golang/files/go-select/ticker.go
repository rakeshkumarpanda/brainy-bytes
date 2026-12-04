package main

import (
	"fmt"
	"time"
)

func heartbeat(done <-chan struct{}, beats chan<- int) {
	t := time.NewTicker(10 * time.Millisecond)
	defer t.Stop()
	n := 0
	for {
		select {
		case <-t.C:
			n++
		case <-done:
			beats <- n
			return
		}
	}
}

func main() {
	done := make(chan struct{})
	beats := make(chan int)
	go heartbeat(done, beats)
	time.Sleep(55 * time.Millisecond)
	close(done)
	fmt.Println("enough beats:", <-beats >= 3)
}

package main

import (
	"fmt"
	"sync"
	"sync/atomic"
)

var running, peak atomic.Int64

func call(id int, sem chan struct{}, wg *sync.WaitGroup) {
	defer wg.Done()
	sem <- struct{}{}
	defer func() { <-sem }()
	now := running.Add(1)
	for {
		p := peak.Load()
		if now <= p || peak.CompareAndSwap(p, now) {
			break
		}
	}
	running.Add(-1)
}

func main() {
	sem := make(chan struct{}, 3)
	var wg sync.WaitGroup
	for i := range 20 {
		wg.Add(1)
		go call(i, sem, &wg)
	}
	wg.Wait()
	fmt.Println("never more than 3 at once:", peak.Load() <= 3)
}

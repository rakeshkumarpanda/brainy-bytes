package main

import (
	"fmt"
	"sync"
	"sync/atomic"
)

var hits atomic.Int64

var loadConfig = sync.OnceValue(func() string {
	fmt.Println("loading config once")
	return "port=8080"
})

func handle(wg *sync.WaitGroup) {
	defer wg.Done()
	hits.Add(1)
	_ = loadConfig()
}

func main() {
	var wg sync.WaitGroup
	for range 50 {
		wg.Add(1)
		go handle(&wg)
	}
	wg.Wait()
	fmt.Println("hits:", hits.Load(), "config:", loadConfig())
}

package main

import (
	"fmt"
	"sync"
)

var (
	mu    sync.Mutex
	total int
)

func add(wg *sync.WaitGroup) {
	defer wg.Done()
	for range 100 {
		mu.Lock()
		total++
		mu.Unlock()
	}
}

func main() {
	var wg sync.WaitGroup
	for range 10 {
		wg.Add(1)
		go add(&wg)
	}
	wg.Wait()
	fmt.Println(total)
}

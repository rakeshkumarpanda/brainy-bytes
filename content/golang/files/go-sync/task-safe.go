package main

import (
	"fmt"
	"sync"
)

var total int

func add(wg *sync.WaitGroup) {
	defer wg.Done()
	for range 100 {
		total++
	}
}

func main() {
	var wg sync.WaitGroup
	for range 10 {
		wg.Add(1)
		go add(&wg)
	}
	wg.Wait()
	fmt.Println("total is racy, fix it")
}

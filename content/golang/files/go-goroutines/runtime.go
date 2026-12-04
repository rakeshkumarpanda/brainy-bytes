package main

import (
	"fmt"
	"runtime"
	"sync"
)

func main() {
	fmt.Println("cores:", runtime.NumCPU() > 0)
	var wg sync.WaitGroup
	for range 100 {
		wg.Add(1)
		go func(wg *sync.WaitGroup) {
			defer wg.Done()
		}(&wg)
	}
	fmt.Println("goroutines started, more than 1 running:", runtime.NumGoroutine() >= 1)
	wg.Wait()
	runtime.GC()
	fmt.Println("after Wait:", runtime.NumGoroutine())
}

package main

import (
	"fmt"
	"runtime"
	"sync"
)

func main() {
	fmt.Println("start:", runtime.NumGoroutine())
	var wg sync.WaitGroup
	stop := make(chan struct{})
	for i := 0; i < 10000; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			<-stop
		}()
	}
	fmt.Println("parked:", runtime.NumGoroutine())
	close(stop)
	wg.Wait()
	fmt.Println("end:", runtime.NumGoroutine() <= 2)
}

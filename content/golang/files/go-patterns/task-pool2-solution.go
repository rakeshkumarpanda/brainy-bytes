package main

import (
	"fmt"
	"sync"
)

func worker(jobs <-chan int, out chan<- int, wg *sync.WaitGroup) {
	defer wg.Done()
	for n := range jobs {
		out <- n * n
	}
}

func main() {
	jobs := make(chan int)
	out := make(chan int, 5)
	var wg sync.WaitGroup
	for range 2 {
		wg.Add(1)
		go worker(jobs, out, &wg)
	}
	for i := 1; i <= 5; i++ {
		jobs <- i
	}
	close(jobs)
	wg.Wait()
	close(out)
	sum := 0
	for v := range out {
		sum += v
	}
	fmt.Println(sum)
}

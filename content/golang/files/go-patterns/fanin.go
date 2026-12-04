package main

import (
	"fmt"
	"sync"
)

func source(start, end int) <-chan int {
	out := make(chan int)
	go func(out chan<- int) {
		for i := start; i <= end; i++ {
			out <- i
		}
		close(out)
	}(out)
	return out
}

func merge(chans ...<-chan int) <-chan int {
	out := make(chan int)
	var wg sync.WaitGroup
	for _, c := range chans {
		wg.Add(1)
		go func(c <-chan int) {
			defer wg.Done()
			for v := range c {
				out <- v
			}
		}(c)
	}
	go func(wg *sync.WaitGroup) {
		wg.Wait()
		close(out)
	}(&wg)
	return out
}

func main() {
	sum, n := 0, 0
	for v := range merge(source(1, 10), source(11, 20), source(21, 30)) {
		sum += v
		n++
	}
	fmt.Println(n, "numbers, sum", sum)
}

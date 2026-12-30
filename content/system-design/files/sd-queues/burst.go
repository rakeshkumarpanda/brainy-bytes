// 2.5 Queues and async work
// Program "burst" in Go, from the Brainy Bytes System Design subject.
// Run it with go run burst.go.

// A sale begins. Jobs arrive faster than the workers can do them, and later slower.
package main

import "fmt"

func main() {
	arrivals := []int{40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40} // jobs per minute, one number per minute
	workers := 5
	perWorker := 20 // jobs one worker finishes in a minute
	capacity := workers * perWorker

	waiting := 0
	fmt.Println("minute  arrive  done  waiting  a new job waits")
	for i, arrive := range arrivals {
		waiting += arrive
		done := waiting
		if done > capacity {
			done = capacity
		}
		waiting -= done
		fmt.Printf("%6d  %6d  %4d  %7d  %9.1f min\n", i+1, arrive, done, waiting, float64(waiting)/float64(capacity))
	}
}

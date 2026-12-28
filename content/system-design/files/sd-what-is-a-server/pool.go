// 1.1 What happens when you open a link
// Program "pool" in Go, from the Brainy Bytes System Design subject.
// Run it with go run pool.go.

// A web server with a fixed pool of workers. Each request needs one worker for some milliseconds.
// Requests that find every worker busy wait in the backlog.
package main

import (
	"fmt"
	"slices"
)

func main() {
	workers := 2
	arrivals := []int{0, 0, 10, 20, 20, 30} // ms when each request arrives
	service := 50                           // ms each request holds a worker

	freeAt := make([]int, workers) // when each worker is next free
	for i, t := range arrivals {
		w := slices.Index(freeAt, slices.Min(freeAt)) // the worker who is free first
		start := t
		if freeAt[w] > start {
			start = freeAt[w]
		}
		freeAt[w] = start + service
		wait := start - t
		fmt.Printf("request %d: arrives %3d ms, worker %d, waits %3d ms, done at %3d ms\n", i+1, t, w+1, wait, freeAt[w])
	}
	fmt.Println("last answer at", slices.Max(freeAt), "ms")
}

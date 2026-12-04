package main

import (
	"fmt"
	"sync"
)

type Job struct{ ID, Size int }
type Result struct{ ID, Pages int }

func worker(jobs <-chan Job, results chan<- Result, wg *sync.WaitGroup) {
	defer wg.Done()
	for j := range jobs {
		results <- Result{ID: j.ID, Pages: j.Size / 2}
	}
}

func main() {
	jobs := make(chan Job)
	results := make(chan Result, 10)
	var wg sync.WaitGroup
	for range 3 {
		wg.Add(1)
		go worker(jobs, results, &wg)
	}
	for i := 1; i <= 10; i++ {
		jobs <- Job{ID: i, Size: i * 10}
	}
	close(jobs)
	wg.Wait()
	close(results)

	total := 0
	for r := range results {
		total += r.Pages
	}
	fmt.Println("pages printed:", total)
}

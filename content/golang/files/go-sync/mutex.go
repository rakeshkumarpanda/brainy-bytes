package main

import (
	"fmt"
	"sync"
)

type Counter struct {
	mu sync.Mutex
	n  map[string]int
}

func (c *Counter) Inc(key string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.n[key]++
}

func (c *Counter) Get(key string) int {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.n[key]
}

func visit(c *Counter, page string, wg *sync.WaitGroup) {
	defer wg.Done()
	c.Inc(page)
}

func main() {
	c := &Counter{n: map[string]int{}}
	var wg sync.WaitGroup
	for i := range 30 {
		wg.Add(1)
		page := "home"
		if i%3 == 0 {
			page = "about"
		}
		go visit(c, page, &wg)
	}
	wg.Wait()
	fmt.Println(c.Get("home"), c.Get("about"))
}

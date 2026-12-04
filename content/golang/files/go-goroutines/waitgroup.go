package main

import (
	"fmt"
	"sync"
)

func fetch(id int, sizes []int, wg *sync.WaitGroup) {
	defer wg.Done()
	sizes[id] = (id + 1) * 100
}

func main() {
	var wg sync.WaitGroup
	sizes := make([]int, 4)
	for i := range 4 {
		wg.Add(1)
		go fetch(i, sizes, &wg)
	}
	wg.Wait()
	fmt.Println(sizes)
}

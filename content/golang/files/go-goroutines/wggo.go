package main

import (
	"fmt"
	"sync"
)

func main() {
	var wg sync.WaitGroup
	results := make([]string, 3)
	for i, city := range []string{"Pune", "Delhi", "Chennai"} {
		wg.Go(func() {
			results[i] = "weather for " + city
		})
	}
	wg.Wait()
	fmt.Println(results)
}

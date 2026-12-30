// 2.2 Caching patterns and failures
// Program "hitrate" in Go, from the Brainy Bytes System Design subject.
// Run it with go run hitrate.go.

// What a hit rate means for the user and for the database.
package main

import "fmt"

// thousands writes 10000 as 10,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	requests := 10_000     // reads per second
	cacheMs, dbMs := 1, 20 // one look in the cache, one query

	fmt.Println("hit rate   average time   queries per second at the database")
	for _, hit := range []int{0, 50, 80, 90, 95, 99} {
		miss := 100 - hit
		// everybody pays the look, only misses pay the query
		average := float64(cacheMs) + float64(dbMs*miss)/100
		queries := requests * miss / 100
		fmt.Printf("%4d%%      %5.1f ms       %6s\n", hit, average, thousands(queries))
	}
}

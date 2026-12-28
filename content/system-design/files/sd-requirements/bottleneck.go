// 1.4 Requirements, availability and scalability
// Program "bottleneck" in Go, from the Brainy Bytes System Design subject.
// Run it with go run bottleneck.go.

// @note The queries_each of the text is queriesEach here.
// Adding app servers helps until something they share is full. Here they share one database.
package main

import (
	"fmt"
	"math"
)

// thousands writes 10000 as 10,000.
func thousands(x float64) string {
	n := int(math.Round(x))
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%d,%03d", n/1000, n%1000)
}

func main() {
	oneApp := 500.0     // requests a second one app server can handle
	database := 4_000.0 // queries a second the database can handle
	queriesEach := 2.0  // queries one request needs

	for _, cacheHit := range []float64{0.0, 0.8} {
		dbLimit := database / (queriesEach * (1 - cacheHit)) // only cache misses reach the database
		fmt.Printf("cache answers %.0f%% of the queries, so the database allows %s requests a second\n", cacheHit*100, thousands(dbLimit))
		for _, apps := range []int{1, 2, 4, 8, 16, 32} {
			wanted := float64(apps) * oneApp
			served, full := wanted, "app servers"
			if wanted > dbLimit {
				served, full = dbLimit, "database"
			}
			fmt.Printf("  %2d app servers -> %6s requests a second, limited by the %s\n", apps, thousands(served), full)
		}
	}
}

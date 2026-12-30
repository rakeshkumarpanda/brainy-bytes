// 7.3 Changing code and settings safely
// Program "canary" in Go, from the Brainy Bytes System Design subject.
// Run it with go run canary.go.

// How long must the canary sing before we may believe it?
package main

import (
	"fmt"
	"math"
)

var (
	traffic = 100.0 // requests per second for the whole service
	usual   = 0.005 // 0.5 percent fail also on good days
)

// thousands writes 10000 as 10,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

// needed says how many requests it takes until the surplus of errors is three times as large as the usual scatter.
func needed(bad float64) int {
	return int(math.Ceil(9 * usual * (1 - usual) / math.Pow(bad-usual, 2)))
}

func main() {
	fmt.Println("new version   needs      1 % canary   5 % canary  25 % canary   extra errors until then")
	for _, bad := range []float64{0.05, 0.02, 0.01, 0.007} {
		n := needed(bad)
		fmt.Printf("%5.1f%%   %8s req", 100*bad, thousands(n))
		for _, share := range []float64{0.01, 0.05, 0.25} {
			fmt.Printf("%9.1f min", float64(n)/(traffic*share)/60)
		}
		fmt.Printf("%12.0f\n", float64(n)*(bad-usual))
	}

	n := 200.0
	fmt.Printf("\nin %.0f requests of a healthy version we expect %.0f error, give or take %.0f\n",
		n, n*usual, math.Sqrt(n*usual))
}

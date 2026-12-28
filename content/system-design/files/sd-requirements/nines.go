// 1.4 Requirements, availability and scalability
// Program "nines" in Go, from the Brainy Bytes System Design subject.
// Run it with go run nines.go.

// How much downtime does each availability target allow?
package main

import (
	"fmt"
	"math"
)

func pretty(seconds float64) string {
	switch {
	case seconds >= 86_400:
		return fmt.Sprintf("%.1f days", seconds/86_400)
	case seconds >= 3_600:
		return fmt.Sprintf("%.1f hours", seconds/3_600)
	case seconds >= 60:
		return fmt.Sprintf("%.1f minutes", seconds/60)
	}
	return fmt.Sprintf("%.1f seconds", seconds)
}

// thousands writes 25000 as 25,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	const day = 86_400
	const requestsADay = 2_500_000
	fmt.Println("target    per year      per 30 days    failed requests a day")
	for _, percent := range []float64{99.0, 99.9, 99.99, 99.999} {
		bad := 1 - percent/100 // the share that may fail
		year, month := pretty(bad*365*day), pretty(bad*30*day)
		failed := int(math.Round(bad * requestsADay))
		fmt.Printf("%-7v   %-12s  %-13s  %s\n", percent, year, month, thousands(failed))
	}
}

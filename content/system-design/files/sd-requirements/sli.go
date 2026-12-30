// 1.4 Requirements, availability and scalability
// Program "sli" in Go, from the Brainy Bytes System Design subject.
// Run it with go run sli.go.

// One week of a checkout service. For each day: all requests, failed requests, and answers slower than 300 ms.
package main

import (
	"fmt"
	"math"
)

type day struct {
	name                   string
	requests, failed, slow int
}

// thousands writes 7000 as 7,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	week := []day{
		{"Mon", 1_000_000, 180, 120}, {"Tue", 1_000_000, 150, 100}, {"Wed", 1_000_000, 210, 190},
		{"Thu", 1_000_000, 2_600, 500}, {"Fri", 1_000_000, 200, 150}, {"Sat", 1_000_000, 110, 90},
		{"Sun", 1_000_000, 170, 130},
	}
	slo := 0.999 // 99.9 percent of requests must be good

	total := 0
	for _, d := range week {
		total += d.requests
	}
	budget := float64(total) * (1 - slo) // bad requests we may have in this week
	fmt.Printf("budget for the week: %s bad requests out of %s\n", thousands(int(math.Round(budget))), thousands(total))
	used := 0
	for _, d := range week {
		bad := d.failed + d.slow
		used += bad
		sli := 1 - float64(bad)/float64(d.requests)
		fmt.Printf("%s  SLI %.3f%%   used %4.1f%% today, %5.1f%% so far\n", d.name, sli*100, float64(bad)/budget*100, float64(used)/budget*100)
	}
	left := int(math.Round(budget - float64(used)))
	fmt.Printf("SLI of the week %.3f%%, budget left %s requests\n", (1-float64(used)/float64(total))*100, thousands(left))
}

// 1.5 The design interview method
// Program "burst" in Go, from the Brainy Bytes System Design subject.
// Run it with go run burst.go.

// A burst of 20,000 scans a second for one minute meets workers that store fewer. The queue holds the rest.
package main

import "fmt"

// thousands writes 960000 as 960,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	normal, burstRate, burstSeconds := 4_000, 20_000, 60

	for _, workers := range []int{4_000, 6_000, 10_000} {
		longest := (burstRate - workers) * burstSeconds // what flows in and does not flow out
		spare := workers - normal                       // what is left to empty the queue afterwards
		end := "never empty again"
		if spare > 0 {
			end = fmt.Sprintf("empty after %.0f s", float64(burstSeconds)+float64(longest)/float64(spare))
		}
		fmt.Printf("workers store %6s/s: up to %7s waiting, the last one waits %3.0f s, %s\n",
			thousands(workers), thousands(longest), float64(longest)/float64(workers), end)
	}
}

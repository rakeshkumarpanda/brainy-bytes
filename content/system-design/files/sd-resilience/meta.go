// 6.7 Resilience: when the neighbours are in trouble
// Program "meta" in Go, from the Brainy Bytes System Design subject.
// Run it with go run meta.go.

// The example of the HotOS paper: a database that can answer 300 requests per second, and an outage of 10 seconds.
package main

import "fmt"

const (
	limit = 300
	never = 1_000_000
)

// fresh: requests per second. budget: at most so many retries per second. push: second in which we let only 100 in.
func day(fresh, budget, push int) string {
	failed, backAt := 0, 0
	for second := 1; second <= 60; second++ {
		gone := 11 <= second && second <= 20 // the network is away
		arriving := fresh
		if push <= second && second < push+3 {
			arriving = 100
		}
		demand := arriving + min(failed, budget)
		ok := !gone && demand <= limit // above the limit every answer is too late
		if ok {
			failed = 0
		} else {
			failed = arriving // each failed request is repeated once
		}
		if second > 20 && ok && backAt == 0 {
			backAt = second
		}
	}
	if backAt == 0 {
		return "still down after 60 seconds"
	}
	return fmt.Sprint("works again in second ", backAt)
}

func main() {
	for _, fresh := range []int{140, 150, 160, 280} {
		fmt.Printf("%d per second, every failure repeated once: %s\n", fresh, day(fresh, never, never))
	}
	fmt.Println("280 per second, at most 15 retries per second:", day(280, 15, never))
	fmt.Println("280 per second, only 100 let in from second 40 to 42:", day(280, never, 40))
}

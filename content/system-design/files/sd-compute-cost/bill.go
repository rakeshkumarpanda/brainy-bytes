// 7.7 Compute, autoscaling and cost
// Program "bill" in Go, from the Brainy Bytes System Design subject.
// Run it with go run bill.go.

// The same work for one month, once as a function and once as containers.
// Prices of AWS for N. Virginia, read on 25 December 2026, in dollars. The free amounts are left out.
package main

import (
	"fmt"
	"math"
)

const (
	gbSecond   = 0.0000166667     // function: one GB of memory for one second
	perRequest = 0.20 / 1_000_000 // function: every request
	coreHour   = 0.04048          // container: one core for one hour
	gbHour     = 0.004445         // container: one GB for one hour
	hours      = 730              // an average month
)

func function(rate, seconds, gb float64) float64 {
	requests := rate * 3600 * hours
	return requests * (seconds*gb*gbSecond + perRequest)
}

func containers(rate, seconds, atOnce float64) (count int, cost float64) {
	busy := rate * seconds // Little's law: requests in work at the same moment
	count = max(2, int(math.Ceil(busy/atOnce)))
	return count, float64(count) * (1*coreHour + 2*gbHour) * hours
}

func main() {
	for _, rate := range []float64{0.1, 1, 10, 15, 100} {
		f := function(rate, 0.1, 1)
		n, c := containers(rate, 0.1, 20)
		cheaper := "containers"
		if f < c {
			cheaper = "function"
		}
		fmt.Printf("%5v per second: function %7.2f, %d containers %6.2f, cheaper: %s\n", rate, f, n, c, cheaper)
	}

	alwaysBusy := 2 * gbSecond * 3600 * hours // a function with 2 GB that never rests
	_, two := containers(0, 0, 1)
	fmt.Printf("2 GB, busy all month: function %.2f, one container %.2f\n", alwaysBusy, two/2)
	fmt.Printf("equal when the function is busy %.0f%% of the time\n", 100*two/2/alwaysBusy)
}

// 1.3 Latency numbers, percentiles and estimation
// Program "fanout" in Go, from the Brainy Bytes System Design subject.
// Run it with go run fanout.go.

// The tail at scale: a request waits for its slowest server.
package main

import (
	"fmt"
	"math"
)

func main() {
	q := 0.01 // one server is slow on 1 percent of requests
	fmt.Println("servers   plain   with a second try")
	for _, n := range []float64{1, 10, 50, 100, 500} {
		slow := 1 - math.Pow(1-q, n)     // at least one of n answers is slow
		hedged := 1 - math.Pow(1-q*q, n) // slow only when two servers are slow together
		fmt.Printf("%7.0f  %5.1f%%   %5.1f%%\n", n, 100*slow, 100*hedged)
	}
}

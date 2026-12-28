// 4.1 The trouble with distributed systems
// Program "fleet" in Go, from the Brainy Bytes System Design subject.
// Run it with go run fleet.go.

// How often is everything healthy at the same time? One machine is down 0.1 percent of the time.
package main

import (
	"fmt"
	"math"
)

const down = 0.001

func main() {
	fmt.Println("machines   all healthy   something is broken   broken on average")
	for _, n := range []int{1, 10, 100, 1000, 10000} {
		allOk := math.Pow(1-down, float64(n))
		fmt.Printf("%8d   %10.2f%%   %18.2f%%   %17.3f\n", n, 100*allOk, 100*(1-allOk), float64(n)*down)
	}

	// the same question for one request that must touch several machines, one after the other
	fmt.Println()
	for _, touched := range []int{1, 5, 20} {
		fmt.Printf("a request that needs %2d machines succeeds %.2f%% of the time\n", touched, 100*math.Pow(1-down, float64(touched)))
	}
}

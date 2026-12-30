// 4.1 The trouble with distributed systems
// Program "phi" in Go, from the Brainy Bytes System Design subject.
// Run it with go run phi.go.

// The phi detector does not say dead or alive. It says how surprising the silence is.
package main

import (
	"fmt"
	"math"
)

func phi(silence float64, gaps []float64) float64 {
	mean := 0.0
	for _, g := range gaps {
		mean += g / float64(len(gaps))
	}
	squares := 0.0
	for _, g := range gaps {
		squares += (g - mean) * (g - mean)
	}
	spread := math.Sqrt(squares / float64(len(gaps)))
	spread = max(spread, 50) // never believe that a line is perfect
	later := 0.5 * math.Erfc((silence-mean)/(spread*math.Sqrt2))
	return -math.Log10(later) // the logarithm of 0 is -Inf, so phi becomes +Inf
}

func main() {
	calm := []float64{1000, 990, 1010, 1005, 995, 1000, 1010, 990}  // ms between heartbeats, a good line
	shaky := []float64{700, 1500, 900, 1300, 600, 1400, 1000, 1100} // the same average, a bad line

	fmt.Println("silence   phi on the calm line   phi on the shaky line")
	for _, silence := range []float64{1000, 1100, 1200, 1300, 1500, 2000, 2500} {
		fmt.Printf("%5.0f ms   %20.1f   %21.1f\n", silence, phi(silence, calm), phi(silence, shaky))
	}
}

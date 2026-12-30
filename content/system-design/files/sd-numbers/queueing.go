// 1.3 Latency numbers, percentiles and estimation
// Program "queueing" in Go, from the Brainy Bytes System Design subject.
// Run it with go run queueing.go.

// Why servers slow down long before 100 percent busy. A simple queue (M/M/1):
// time in system W = service time / (1 - utilisation)
package main

import "fmt"

func main() {
	serviceMs := 10.0
	for _, busy := range []float64{0.10, 0.50, 0.70, 0.80, 0.90, 0.95, 0.99} {
		w := serviceMs / (1 - busy)
		fmt.Printf("%3.0f%% busy -> a request spends %6.0f ms inside (%4.0f x the work)\n", 100*busy, w, w/serviceMs)
	}
}

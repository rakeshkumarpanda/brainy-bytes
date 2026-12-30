// 6.8 Monolith to microservices and back
// Program "prime" in Go, from the Brainy Bytes System Design subject.
// Run it with go run prime.go.

// Our own model of the two designs, with invented prices. Only the shape of the result means something.
package main

import (
	"fmt"
	"math"
)

const (
	step, request, machine = 25.0, 0.5, 70.0 // invented: per million steps, per million store requests, per machine and day
	seconds                = 86_400          // one day
	steps, detectors       = 4, 3            // the conductor needs four steps for each second of a stream
	perMachine             = 50              // so many streams fit into one machine
)

// manyParts counts for each second of each stream some steps of the conductor, one save, one load for each detector.
func manyParts(streams int) (float64, float64) {
	n := float64(streams * seconds)
	return n * steps / 1e6 * step, n * (1 + detectors) / 1e6 * request
}

func oneProcess(streams int) float64 {
	machines := math.Ceil(float64(streams) / perMachine) // rounded up
	return machines * machine
}

// money puts a comma after the thousands.
func money(x float64) string {
	n := int(math.Round(x))
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%d,%03d", n/1000, n%1000)
}

func main() {
	fmt.Println("streams   steps    store   together   one process")
	for _, streams := range []int{1, 10, 100, 1000} {
		a, b := manyParts(streams)
		fmt.Printf("%7d %7s %8s %10s %13s\n", streams, money(a), money(b), money(a+b), money(oneProcess(streams)))
	}

	limit := 800 // invented: steps per second that the account allows
	fmt.Println("streams until the limit of the conductor:", limit/steps)
}

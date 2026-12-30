// 6.7 Resilience: when the neighbours are in trouble
// Program "jitter" in Go, from the Brainy Bytes System Design subject.
// Run it with go run jitter.go.

// 1,000 clients fail in the same moment. When do they come back? We count the arrivals in each 100 ms.
package main

import (
	"fmt"
	"math/rand/v2"
)

func arrivals(pause func(attempt int) float64) map[int]int {
	buckets := map[int]int{}
	for range 1000 {
		t := 0.0
		for attempt := range 4 {
			t += pause(attempt)
			buckets[int(t/100)]++
		}
	}
	return buckets
}

func main() {
	random := rand.New(rand.NewPCG(7, 7))
	ways := []struct {
		name  string
		pause func(attempt int) float64
	}{
		{"always 1 second", func(int) float64 { return 1000 }},
		{"1, 2, 4, 8 seconds", func(a int) float64 { return float64(int(1000) << a) }},
		{"the same with chance", func(a int) float64 { return random.Float64() * float64(int(1000)<<a) }},
	}
	for _, way := range ways {
		crowd, last := 0, 0
		for bucket, count := range arrivals(way.pause) {
			crowd, last = max(crowd, count), max(last, bucket)
		}
		fmt.Printf("%-22s largest crowd in 100 ms: %5d   last arrival after %.0f s\n", way.name, crowd, float64(last)/10)
	}
}

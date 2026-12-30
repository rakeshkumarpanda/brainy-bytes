// 4.1 The trouble with distributed systems
// Program "timeouts" in Go, from the Brainy Bytes System Design subject.
// Run it with go run timeouts.go.

// Which timeout is right? 10,000 answers of a healthy server, most of them quick, a few slow.
package main

import (
	"fmt"
	"math"
	"math/rand/v2"
	"slices"
)

func main() {
	random := rand.New(rand.NewPCG(15, 15))
	answers := make([]float64, 10_000)
	for i := range answers {
		ms := math.Exp(3 + 0.4*random.NormFloat64()) // around 20 ms
		if random.Float64() < 0.01 {                 // one in a hundred meets a queue or a pause
			ms += 100 + 800*random.Float64()
		}
		answers[i] = ms
	}
	slices.Sort(answers)

	percentile := func(p float64) float64 {
		return answers[int(float64(len(answers))*p/100)-1]
	}

	fmt.Printf("half are done in %.0f ms, 99 percent in %.0f ms, 99.9 percent in %.0f ms\n", percentile(50), percentile(99), percentile(99.9))
	fmt.Println("timeout   healthy answers given up   wait for a dead server, 3 attempts")
	for _, timeout := range []float64{30, 60, 100, 300, 1000, 5000} {
		givenUp := 0
		for _, a := range answers {
			if a > timeout {
				givenUp++
			}
		}
		share := 100 * float64(givenUp) / float64(len(answers))
		fmt.Printf("%5.0f ms   %6d = %5.2f%%            %7.2f s\n", timeout, givenUp, share, 3*timeout/1000)
	}
}

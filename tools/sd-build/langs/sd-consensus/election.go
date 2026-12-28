//@varies The random numbers of Go are others than those of Python, so the shares differ by about one percent and the conclusion is the same.
// Five servers, no leader. How often does the first try elect one, and how long is the gap?
package main

import (
	"fmt"
	"math"
	"math/rand/v2"
	"slices"
)

const servers = 5

func uniform(low, high float64, rnd *rand.Rand) float64 {
	return low + rnd.Float64()*(high-low)
}

// firstTry plays one election. Timers run out at random moments, and whoever is first asks for votes.
func firstTry(low, high, travel float64, rnd *rand.Rand) (elected bool, time float64) {
	timers := make([]float64, servers)
	for i := range timers {
		timers[i] = uniform(low, high, rnd)
	}
	slices.Sort(timers)
	first := timers[0]
	var candidates []float64
	var votes []int
	for _, t := range timers {
		if t <= first+travel { // this one had not heard of the first one yet
			candidates = append(candidates, t)
			votes = append(votes, 1) // each candidate votes for itself
		}
	}
	for range servers - len(candidates) {
		//@ The question of every candidate travels for a random time. The one that arrives first gets the vote.
		choice, earliest := 0, math.Inf(1)
		for c, t := range candidates {
			if arrives := t + uniform(0.5, 1.5, rnd)*travel; arrives < earliest {
				choice, earliest = c, arrives
			}
		}
		votes[choice]++
	}
	return slices.Max(votes) >= 3, first + 2*travel
}

func main() {
	fmt.Println("timer range     elected at the first try   average time")
	const low, tries = 150.0, 10_000
	for _, high := range []float64{150, 155, 175, 200, 300} {
		rnd := rand.New(rand.NewPCG(7, 7))
		good, sum := 0, 0.0
		for range tries {
			elected, time := firstTry(low, high, 10, rnd)
			if elected {
				good++
			}
			sum += time
		}
		fmt.Printf("%.0f to %.0f ms   %21.1f%%   %9.0f ms\n", low, high, 100*float64(good)/tries, sum/tries)
	}
}

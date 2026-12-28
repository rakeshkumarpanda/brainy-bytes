//@varies The random numbers of Go are others than those of Python, so an average can differ by a few tenths of a round and the conclusion is the same.
// A piece of news spreads by gossip: each round, everybody who knows it tells a few others at random.
package main

import (
	"fmt"
	"math/rand/v2"
	"slices"
)

// sample chooses some different machines out of n.
func sample(n, count int, rnd *rand.Rand) []int {
	chosen := make([]int, 0, count)
	for len(chosen) < count {
		if one := rnd.IntN(n); !slices.Contains(chosen, one) {
			chosen = append(chosen, one)
		}
	}
	return chosen
}

func rounds(n, fanout int, lost float64, rnd *rand.Rand) int {
	knows := make([]bool, n)
	knows[0] = true
	informed := []int{0} // the same news as a list: the machines that know it
	count := 0
	for len(informed) < n {
		//@ Only those who knew it before this round may tell it. The new ones stand behind them in the list.
		for range len(informed) {
			for _, other := range sample(n, fanout, rnd) {
				if rnd.Float64() >= lost && !knows[other] {
					knows[other] = true
					informed = append(informed, other)
				}
			}
		}
		count++
	}
	return count
}

func main() {
	fmt.Println("machines   rounds, 3 each   rounds, half of all messages lost   messages for one machine per round")
	for _, n := range []int{10, 100, 1000, 10_000} {
		rnd := rand.New(rand.NewPCG(3, 3))
		clean, noisy := 0, 0
		for range 20 {
			clean += rounds(n, 3, 0, rnd)
		}
		for range 20 {
			noisy += rounds(n, 3, 0.5, rnd)
		}
		fmt.Printf("%8d %14.1f %22.1f %30d\n", n, float64(clean)/20, float64(noisy)/20, 3)
	}

	fmt.Println("everybody asks everybody, 1000 machines:", 1000*999, "messages per round")
}

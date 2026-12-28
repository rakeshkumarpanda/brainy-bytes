//@varies The random numbers of Go are others than those of Python, so the counts differ a little and the conclusion is the same.
// 1,000 requests are placed on 1,000 servers. How full is the fullest server?
package main

import (
	"fmt"
	"math/rand/v2"
	"slices"
)

var random = rand.New(rand.NewPCG(3, 3))

const N = 1000

func fullest(choices int) (most, idle int) {
	load := make([]int, N)
	//@ One experiment: place N requests, each time looking at some random servers.
	for range N {
		best := random.IntN(N)
		for range choices - 1 {
			//@ Of the servers we looked at, take the one with the fewest requests.
			if other := random.IntN(N); load[other] < load[best] {
				best = other
			}
		}
		load[best]++
	}
	for _, n := range load {
		if n == 0 {
			idle++
		}
	}
	return slices.Max(load), idle
}

// Now the balancer sees only an old picture of the load. It is renewed after every 100 requests.
func biggestBurst(rule string) int {
	openNow := make([]int, 20)
	burst := 0
	for range 50 {
		seen, got := slices.Clone(openNow), make([]int, 20) // the picture for the next 100 requests
		//@ All 100 requests of a round use the same old picture.
		for range 100 {
			var s int
			if rule == "least busy" {
				//@ Least busy: the lowest number in the old picture wins, for all 100 of them.
				s = slices.Index(seen, slices.Min(seen))
			} else {
				a := random.IntN(20)
				b := (a + 1 + random.IntN(19)) % 20 // another server than a
				s = a
				//@ Two choices: two random servers, then one comparison in the same old picture.
				if seen[b] < seen[a] {
					s = b
				}
			}
			got[s]++
		}
		burst = max(burst, slices.Max(got))
		for k := range openNow {
			openNow[k] += got[k]
		}
	}
	return burst
}

func main() {
	fmt.Println("look at   fullest server (20 runs)   idle servers")
	for choices := 1; choices <= 3; choices++ {
		var worst []int
		idle := 0
		for range 20 {
			most, empty := fullest(choices)
			worst = append(worst, most)
			idle += empty
		}
		fmt.Printf("%d         %d to %d                     %.0f%%\n", choices, slices.Min(worst), slices.Max(worst), float64(idle)/20/N*100)
	}
	fmt.Println("20 servers, a fair burst would be 5 requests per server")
	for _, rule := range []string{"least busy", "two choices"} {
		fmt.Printf("  %-12s biggest burst on one server: %d\n", rule, biggestBurst(rule))
	}
}

// 2.1 Load balancers, proxies and gateways
// Program "choices" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run choices.go.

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
	for range N {
		best := random.IntN(N)
		for range choices - 1 {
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
		for range 100 {
			var s int
			if rule == "least busy" {
				s = slices.Index(seen, slices.Min(seen))
			} else {
				a := random.IntN(20)
				b := (a + 1 + random.IntN(19)) % 20 // another server than a
				s = a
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

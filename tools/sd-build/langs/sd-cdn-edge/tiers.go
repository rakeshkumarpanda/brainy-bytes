//@varies The random numbers of Go are others than those of Python, so two numbers of the middle column differ a little and the conclusion is the same.
// 100 edge cities, one origin. A page lives 60 seconds at the edge. How often is the origin asked?
package main

import (
	"fmt"
	"math/rand/v2"
)

const (
	cities = 100
	life   = 60
	hour   = 3600
)

var random = rand.New(rand.NewPCG(3, 3))

func oneHour(readersPerSecond int, shield bool) (hitRate float64, origin int) {
	//@ For each city the second at which it got its copy.
	var edge [cities]int
	for city := range edge {
		edge[city] = -life
	}
	middle := -life // when the shield got its copy
	edgeHits, reads := 0, 0
	for second := range hour {
		for range readersPerSecond {
			reads++
			city := random.IntN(cities)
			//@ A fresh copy in this city.
			if second-edge[city] < life {
				edgeHits++
				continue
			}
			if shield && second-middle < life {
				//@ The shield has a fresh copy and fills the city.
				edge[city] = second // the origin sleeps
				continue
			}
			//@ Only here the origin has to work.
			origin++
			middle, edge[city] = second, second
		}
	}
	return float64(edgeHits) / float64(reads), origin
}

// thousands writes 6000 as 6,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	fmt.Println("readers/s   edge hit rate   origin without shield   origin with shield")
	for _, rate := range []int{1, 10, 100} {
		hitRate, alone := oneHour(rate, false)
		_, behind := oneHour(rate, true)
		fmt.Printf("%9d   %11.0f%%   %21s   %18d\n", rate, hitRate*100, thousands(alone), behind)
	}
}

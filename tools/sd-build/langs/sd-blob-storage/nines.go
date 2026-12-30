//@note The standard library of Go has no function for small numbers of combinations except in math/big, so choose calculates it in a short loop.
// How likely is it to lose one object in a year? All disks fail independently here, which is too kind.
package main

import (
	"fmt"
	"math"
)

const fail = 0.02 // 2 of 100 disks die in a year

// choose says in how many ways k things can be picked out of n.
func choose(n, k int) float64 {
	ways := 1.0
	for i := 1; i <= k; i++ {
		ways = ways * float64(n-k+i) / float64(i)
	}
	return ways
}

func loss(pieces, mayLose int, repairHours float64) float64 {
	window := fail * repairHours / 8760 // chance that one given disk dies during a repair
	first := float64(pieces) * fail     // some disk of the group dies first
	return first * choose(pieces-1, mayLose) * math.Pow(window, float64(mayLose))
}

func main() {
	plans := []struct {
		name            string
		pieces, mayLose int
		space           float64
	}{
		{"one copy", 1, 0, 1.0}, {"two copies", 2, 1, 2.0}, {"three copies", 3, 2, 3.0},
		{"4 + 2 pieces", 6, 2, 1.5}, {"10 + 4 pieces", 14, 4, 1.4},
	}
	fmt.Println("way to store     space  repair 1 day  repair 1 hour")
	for _, p := range plans {
		day, hour := loss(p.pieces, p.mayLose, 24), loss(p.pieces, p.mayLose, 1)
		nines := int(-math.Log10(day))
		fmt.Printf("%-16s %5.1f  %12.0e  %13.0e   about %d nines\n", p.name, p.space, day, hour, nines)
	}
}

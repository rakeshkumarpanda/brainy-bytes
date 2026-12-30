//@note Go has no ready function for combinations like itertools in Python. Here a group is a number whose bits say who belongs to it, so two groups share a member when a & b is not 0.
// Why a majority? Two groups of more than half always share a member.
package main

import (
	"fmt"
	"math"
	"math/bits"
)

func alwaysMeet(size int) bool {
	var groups []uint
	//@ The numbers from 0 to 31 are all groups of A, B, C, D and E. Only those with the right number of members stay.
	for g := uint(0); g < 32; g++ {
		if bits.OnesCount(g) == size {
			groups = append(groups, g)
		}
	}
	for _, a := range groups {
		for _, b := range groups {
			if a&b == 0 {
				return false
			}
		}
	}
	return true
}

// comb says how many groups of k can be made out of n.
func comb(n, k int) int {
	count := 1
	for i := 1; i <= k; i++ {
		count = count * (n - k + i) / i
	}
	return count
}

func main() {
	for size := 1; size <= 5; size++ {
		fmt.Printf("groups of %d out of 5: any two share a member: %t\n", size, alwaysMeet(size))
	}

	fmt.Println()
	const down = 0.01 // each machine is down 1 percent of the time
	fmt.Println("machines   majority   may fail   no majority available")
	for _, n := range []int{1, 2, 3, 4, 5, 7} {
		need := n/2 + 1
		bad := 0.0
		//@ No majority is left when k machines are down and fewer than need are running.
		for k := n - need + 1; k <= n; k++ {
			bad += float64(comb(n, k)) * math.Pow(down, float64(k)) * math.Pow(1-down, float64(n-k))
		}
		fmt.Printf("%8d %10d %10d   %9.6f%%\n", n, need, n-need, bad*100)
	}
}

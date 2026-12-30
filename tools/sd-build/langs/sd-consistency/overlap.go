//@varies The random numbers of Go are others than those of Python, so the counts differ a little and the conclusion is the same.
// Three copies, W = 2, R = 2. Quorums overlap, and still a later reader can see an older value.
package main

import (
	"fmt"
	"math/rand/v2"
	"strings"
)

// trial plays one round. The writer sends version 1 to all copies, and the messages arrive one by one. A reads, and then B reads.
func trial(repair bool, rnd *rand.Rand) (a, b int) {
	var arrives [3]int
	for c := range arrives {
		arrives[c] = 1 + rnd.IntN(100) // 1 to 100 ms
	}
	var repaired [3]bool
	read := func(at int) (asked []int, value int) {
		//@ Two of the three copies in a random order.
		asked = rnd.Perm(3)[:2]
		for _, c := range asked {
			if arrives[c] <= at || repaired[c] {
				value = 1
			}
		}
		return asked, value
	}

	start := 1 + rnd.IntN(100)
	asked, a := read(start)
	if repair && a == 1 { // A writes the newest value back before it answers
		for _, c := range asked {
			repaired[c] = true
		}
	}
	_, b = read(start + 5)
	return a, b
}

func main() {
	for _, repair := range []bool{false, true} {
		rnd := rand.New(rand.NewPCG(1, 1))
		var seen [2][2]int // seen[a][b] counts how often A saw a and B saw b
		for range 20_000 {
			a, b := trial(repair, rnd)
			seen[a][b]++
		}
		var counts []string
		for a, row := range seen {
			for b, n := range row {
				if n > 0 {
					counts = append(counts, fmt.Sprintf("A %d then B %d: %d", a, b, n))
				}
			}
		}
		name := "plain quorum:"
		if repair {
			name = "with repair:"
		}
		fmt.Println(name, strings.Join(counts, ", "))
	}
}

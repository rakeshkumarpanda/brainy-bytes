// 3.5 Replication
// Program "quorum" in Go, from the Brainy Bytes System Design subject.
// Run it with go run quorum.go.

// Every possible group of writers against every possible group of readers. How many pairs have no member in common?
package main

import (
	"fmt"
	"slices"
)

// combinations returns all groups of this size from the numbers from, from + 1, ... n - 1.
func combinations(from, n, size int) [][]int {
	if size == 0 {
		return [][]int{{}}
	}
	var groups [][]int
	for first := from; first < n; first++ {
		for _, rest := range combinations(first+1, n, size-1) {
			groups = append(groups, append([]int{first}, rest...))
		}
	}
	return groups
}

// groups counts the pairs of a write group and a read group that have no member in common.
func groups(n, w, r int) (apart, total int) {
	for _, wrote := range combinations(0, n, w) {
		for _, asked := range combinations(0, n, r) {
			total++
			common := slices.ContainsFunc(asked, func(id int) bool { return slices.Contains(wrote, id) })
			if !common {
				apart++
			}
		}
	}
	return apart, total
}

func main() {
	fmt.Println(" N W R   pairs without a common copy   down copies that writing / reading survives")
	for _, plan := range [][3]int{{3, 1, 1}, {3, 2, 1}, {3, 2, 2}, {3, 3, 1}, {5, 3, 2}, {5, 3, 3}} {
		n, w, r := plan[0], plan[1], plan[2]
		apart, total := groups(n, w, r)
		percent := 100 * float64(apart) / float64(total)
		fmt.Printf(" %d %d %d   %3d of %3d = %3.0f%%                %d / %d\n", n, w, r, apart, total, percent, n-w, n-r)
	}

	// a majority read when the write reached only one copy before the writer crashed
	fmt.Println()
	versions := []int{2, 1, 1}
	for _, asked := range combinations(0, 3, 2) {
		newest := max(versions[asked[0]], versions[asked[1]])
		fmt.Printf("asked copies [%d, %d] -> version %d\n", asked[0]+1, asked[1]+1, newest)
	}
}

//@note The function sort.Search does the halving that bisect_right does in the Python version. The last four bytes of the md5 are the remainder of the division by 2 to the power of 32.
package main

import (
	"cmp"
	"crypto/md5"
	"encoding/binary"
	"fmt"
	"slices"
	"sort"
)

func h(text string) uint32 {
	//@ The hash must be the same on every machine and after every restart. The hash/maphash of Go is not.
	sum := md5.Sum([]byte(text))
	return binary.BigEndian.Uint32(sum[12:])
}

type point struct {
	place uint32
	node  string
}

type Ring []point

func NewRing(nodes []string, points int) Ring {
	var ring Ring
	for _, node := range nodes {
		for i := range points {
			//@ Each machine appears as often as it has points.
			ring = append(ring, point{h(fmt.Sprintf("%s/%d", node, i)), node})
		}
	}
	slices.SortFunc(ring, func(a, b point) int { return cmp.Compare(a.place, b.place) })
	return ring
}

// Owners walks clockwise from the key and takes the first different machines.
func (r Ring) Owners(key string, copies int) []string {
	place := h(key)
	//@ The halving. The remainder three lines further down jumps over the top of the circle.
	i := sort.Search(len(r), func(i int) bool { return r[i].place > place })
	var found []string
	for ; len(found) < copies; i++ {
		node := r[i%len(r)].node
		//@ Copies must be on different machines, so further places of the same one are skipped.
		if !slices.Contains(found, node) {
			found = append(found, node)
		}
	}
	return found
}

func main() {
	keys := make([]string, 20_000)
	moved := 0
	for i := range keys {
		keys[i] = fmt.Sprintf("user:%d", i)
		if h(keys[i])%5 != h(keys[i])%6 {
			moved++
		}
	}
	percent := func(part int) float64 { return 100 * float64(part) / float64(len(keys)) }
	old, larger := []string{"n1", "n2", "n3", "n4", "n5"}, []string{"n1", "n2", "n3", "n4", "n5", "n6"}
	fmt.Printf("hash modulo:      %5.1f%% of the keys move\n", percent(moved))
	for _, points := range []int{1, 16, 256} {
		a, b := NewRing(old, points), NewRing(larger, points)
		load, givers := map[string]int{}, map[string]bool{}
		gone, fullest, onlyN6 := 0, 0, true
		for _, key := range keys {
			before, after := a.Owners(key, 1)[0], b.Owners(key, 1)[0]
			load[before]++
			fullest = max(fullest, load[before])
			if before != after {
				gone++
				givers[before] = true
				onlyN6 = onlyN6 && after == "n6"
			}
		}
		fmt.Printf("%3d points each:  %5.1f%% move, all of them to n6: %t, fullest / average = %.2f, given by %d machines\n",
			points, percent(gone), onlyN6, float64(fullest)/float64(len(keys)/5), len(givers))
	}

	ring := NewRing(old, 256)
	fmt.Println("three copies of user:7 are on", ring.Owners("user:7", 3))
	without := NewRing([]string{"n1", "n3", "n4", "n5"}, 256)
	heirs := map[string]int{}
	for _, key := range keys {
		if ring.Owners(key, 1)[0] == "n2" {
			heirs[without.Owners(key, 1)[0]]++
		}
	}
	fmt.Println("n2 fails, its keys go to", heirs) // Println sorts the keys of a map
}

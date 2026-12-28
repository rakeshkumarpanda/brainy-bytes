//@note The ring is a sorted slice. The function sort.Search does a binary search in it, which is the work of bisect in the Python version.
// 1,000 users are pinned to servers by a hash. Then a fifth server is added. How many users move?
package main

import (
	"cmp"
	"crypto/sha256"
	"encoding/binary"
	"fmt"
	"slices"
	"sort"
)

func h(text string) uint32 {
	//@ A hash: the same text always gives the same number, and it looks random. The first 4 bytes are enough.
	sum := sha256.Sum256([]byte(text))
	return binary.BigEndian.Uint32(sum[:4])
}

type point struct {
	at     uint32
	server int
}

func byModulo(users []uint32, n int) []int {
	var servers []int
	for _, u := range users {
		//@ The simple rule: the remainder after dividing by the number of servers.
		servers = append(servers, int(u%uint32(n)))
	}
	return servers
}

func byRing(users []uint32, n, points int) []int {
	var ring []point
	for s := range n {
		for p := range points {
			//@ Each server gets several points on the ring under different names.
			ring = append(ring, point{h(fmt.Sprintf("server-%d-%d", s, p)), s})
		}
	}
	slices.SortFunc(ring, func(a, b point) int { return cmp.Compare(a.at, b.at) })
	var servers []int
	for _, u := range users {
		//@ sort.Search finds the next point clockwise. The remainder jumps over the top of the ring.
		i := sort.Search(len(ring), func(i int) bool { return ring[i].at > u })
		servers = append(servers, ring[i%len(ring)].server)
	}
	return servers
}

func report(name string, before, after []int) {
	moved, sizes := 0, [5]int{}
	for i, server := range after {
		//@ Compare the server of each user before and after the change.
		if before[i] != server {
			moved++
		}
		sizes[server]++
	}
	fmt.Printf("%-22s moved %3.0f%%   users per server %v\n", name, 100*float64(moved)/float64(len(after)), sizes)
}

func main() {
	var users []uint32
	for i := range 1000 {
		users = append(users, h(fmt.Sprintf("user-%d", i)))
	}
	report("hash modulo N", byModulo(users, 4), byModulo(users, 5))
	report("ring, 1 point each", byRing(users, 4, 1), byRing(users, 5, 1))
	report("ring, 100 points each", byRing(users, 4, 100), byRing(users, 5, 100))
}

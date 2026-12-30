// 5.4 Batch and stream processing
// Program "joins" in Go, from the Brainy Bytes System Design subject.
// Run it with go run joins.go.

package main

import (
	"fmt"
	"hash/crc32"
	"math/rand/v2"
	"slices"
)

const machines = 4

type sale struct {
	shop   string
	rupees int
}

func homeOf(key string) int {
	return int(crc32.ChecksumIEEE([]byte(key)) % machines)
}

// shuffleJoin sends both tables over the network, so that equal keys meet on one machine.
func shuffleJoin(rows []sale) (moved int, load []int) {
	load = make([]int, machines)
	for i, row := range rows {
		target := homeOf(row.shop)
		if target != i%machines { // row i lies on machine i % 4 at the start
			moved++
		}
		load[target]++
	}
	return moved, load
}

// broadcastJoin leaves the large table where it is and copies the small one to every machine.
func broadcastJoin(rows []sale, shops map[string]string) (moved int, load []int) {
	load = make([]int, machines)
	for i := range load {
		load[i] = len(rows) / machines
	}
	return len(shops) * machines, load
}

// saltedJoin cuts the hot key into pieces: s7#0, s7#1 and so on. The other table is copied for each piece.
func saltedJoin(rows []sale, hot string, pieces int) []int {
	load := make([]int, machines)
	for i, row := range rows {
		key := row.shop
		if key == hot {
			key = fmt.Sprintf("%s#%d", hot, i%pieces)
		}
		load[homeOf(key)]++
	}
	return load
}

func show(load []int) string {
	return fmt.Sprintf("load %v, slowest %d", load, slices.Max(load))
}

func main() {
	random := rand.New(rand.NewPCG(3, 3))
	shops := map[string]string{} // a small table, 100 rows
	for n := range 100 {
		shops[fmt.Sprintf("s%d", n)] = fmt.Sprintf("city %d", n%5)
	}
	sales := make([]sale, 20_000) // a large one
	for i := range sales {
		sales[i] = sale{fmt.Sprintf("s%d", random.IntN(100)), 10}
	}
	skewed := slices.Clone(sales) // half of all sales in one shop
	for i := range skewed {
		if random.Float64() < 0.5 {
			skewed[i] = sale{"s7", 10}
		}
	}

	for _, set := range []struct {
		name string
		rows []sale
	}{{"even", sales}, {"skewed", skewed}} {
		moved, load := shuffleJoin(set.rows)
		fmt.Printf("%-7s shuffle:   %6d rows moved, %s\n", set.name, moved, show(load))
		moved, load = broadcastJoin(set.rows, shops)
		fmt.Printf("%-7s broadcast: %6d rows moved, %s\n", set.name, moved, show(load))
	}
	fmt.Printf("skewed  salted:                       %s\n", show(saltedJoin(skewed, "s7", 8)))
}

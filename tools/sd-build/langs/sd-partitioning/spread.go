//@note Python reads all 16 bytes of the md5 as one large number. Here the last four bytes are enough, because they alone decide the remainder of a division by 4.
package main

import (
	"crypto/md5"
	"encoding/binary"
	"fmt"
	"slices"
	"strings"
)

func h(text string) uint32 { // the same text gives the same number on every machine
	sum := md5.Sum([]byte(text))
	return binary.BigEndian.Uint32(sum[12:])
}

func show(title string, counts []int) {
	fmt.Printf("%-34s %5d %5d %5d %5d\n", title, counts[0], counts[1], counts[2], counts[3])
}

var days = []string{"2026-12-22", "2026-12-23", "2026-12-24"} // machine 0 below the first border, and so on

func rangeOf(key string) int {
	machine := 0
	for _, day := range days {
		if key >= day {
			machine++
		}
	}
	return machine
}

// once writes every machine once and in order.
func once(machines []int) string {
	slices.Sort(machines)
	return strings.ReplaceAll(fmt.Sprint(slices.Compact(machines)), " ", ", ")
}

func main() {
	// 9,000 orders of one busy hour, 9 to 10 o'clock on 24 December, and four machines
	var orders []string
	for m := range 60 {
		for s := 1; s < 60; s += 2 {
			for n := range 5 {
				orders = append(orders, fmt.Sprintf("2026-12-24 09:%02d:%02d #%d", m, s, n))
			}
		}
	}

	byRange, byHash := make([]int, 4), make([]int, 4)
	for _, key := range orders {
		byRange[rangeOf(key)]++
		byHash[h(key)%4]++
	}
	fmt.Printf("%d,%03d orders of one hour\n", len(orders)/1000, len(orders)%1000)
	show("ranges of the date", byRange)
	show("hash of the whole key", byHash)

	// a report for one minute: which machines must be asked?
	count := 0
	ranges, hashes := []int{}, []int{}
	for _, key := range orders {
		if strings.HasPrefix(key, "2026-12-24 09:30") {
			count++
			ranges = append(ranges, rangeOf(key))
			hashes = append(hashes, int(h(key)%4))
		}
	}
	fmt.Println("one minute has", count, "orders")
	fmt.Println("  ranges: machines", once(ranges))
	fmt.Println("  hash:   machines", once(hashes))

	// both at once: the hash of the shop chooses the machine, inside it the rows are sorted by time
	var shops [40]uint32
	for i := range shops {
		shops[i] = h(fmt.Sprintf("shop-%d", i)) % 4
	}
	load := make([]int, 4)
	for i := range orders {
		load[shops[i%40]]++
	}
	show("hash of the shop, then the time", load)
	fmt.Println("one minute of shop-7: machines", shops[7:8])
}

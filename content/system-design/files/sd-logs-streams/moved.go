// 5.1 Logs, Kafka and brokers
// Program "moved" in Go, from the Brainy Bytes System Design subject.
// Run it with go run moved.go.

// How many keys move to another partition when the number of partitions changes?
package main

import (
	"fmt"
	"hash/crc32"
)

func moved(keys []string, old, now uint32) int {
	count := 0
	for _, k := range keys {
		if h := crc32.ChecksumIEEE([]byte(k)); h%old != h%now {
			count++
		}
	}
	return count
}

func main() {
	var keys []string
	for n := range 12_000 {
		keys = append(keys, fmt.Sprintf("order-%d", n))
	}
	for _, now := range []uint32{7, 8, 12} {
		share := 100 * float64(moved(keys, 6, now)) / float64(len(keys))
		fmt.Printf("from 6 to %2d partitions: %.0f%% of the keys move\n", now, share)
	}
}

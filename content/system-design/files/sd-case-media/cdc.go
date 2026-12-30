// 8.8 Design video streaming and file sync
// Program "cdc" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run cdc.go.

// Cut a file into blocks in two ways, put one byte in at the front, and see how much must be sent again.
package main

import (
	"crypto/sha256"
	"fmt"
	"math/rand/v2"
	"slices"
)

var gear [256]uint32 // one random number for each possible byte

func fixed(data []byte) [][]byte {
	const size = 2048
	return slices.Collect(slices.Chunk(data, size))
}

func byContent(data []byte) (parts [][]byte) {
	const low, high = 512, 8192
	start, h := 0, uint32(0)
	for i, b := range data {
		h = h<<1 + gear[b] // only the last 32 bytes have a say
		length := i + 1 - start
		if length >= low && h>>21 == 0 || length == high { // true for about 1 of 2,048 places
			parts = append(parts, data[start:i+1])
			start = i + 1
		}
	}
	if start < len(data) {
		parts = append(parts, data[start:])
	}
	return parts
}

func again(cut func([]byte) [][]byte, before, now []byte) string {
	known := map[[32]byte]bool{}
	for _, part := range cut(before) {
		known[sha256.Sum256(part)] = true
	}
	parts := cut(now)
	fresh, bytes := 0, 0
	for _, part := range parts {
		if !known[sha256.Sum256(part)] {
			fresh++
			bytes += len(part)
		}
	}
	return fmt.Sprintf("%d blocks, %d to send, %d bytes", len(parts), fresh, bytes)
}

func main() {
	dice := rand.New(rand.NewPCG(1, 1))
	file := make([]byte, 60_000)
	for i := range file {
		file[i] = byte(dice.Uint32())
	}
	for i := range gear {
		gear[i] = dice.Uint32()
	}

	changes := []struct {
		name string
		now  []byte
	}{
		{"one byte at the front", slices.Concat([]byte("X"), file)},
		{"ten bytes in the middle", slices.Concat(file[:30_000], []byte("0123456789"), file[30_000:])},
		{"one byte replaced", slices.Concat(file[:30_000], []byte("X"), file[30_001:])},
	}
	for _, change := range changes {
		fmt.Println(change.name)
		fmt.Println("   equal size:", again(fixed, file, change.now))
		fmt.Println("   by content:", again(byContent, file, change.now))
	}
}

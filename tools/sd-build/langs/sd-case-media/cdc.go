//@note A uint32 in Go has exactly 32 bits and drops what does not fit, so the sliding number needs no & as in Python. A part is a slice, a view into the file, so cutting copies nothing.
//@varies The random bytes of Go are others than those of Python, so the blocks by content are cut at other places. The blocks of equal size give the same numbers, and the conclusion is the same.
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
	//@ The usual way: a cut after every 2,048 bytes.
	return slices.Collect(slices.Chunk(data, size))
}

func byContent(data []byte) (parts [][]byte) {
	const low, high = 512, 8192
	start, h := 0, uint32(0)
	for i, b := range data {
		//@ The sliding number. Old bytes are pushed out on the left, so only the last 32 count.
		h = h<<1 + gear[b] // only the last 32 bytes have a say
		length := i + 1 - start
		//@ Cut where the first eleven bits are zero, but not too early and not too late.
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

//@note The machines are numbered from 0 to 7, so a plain list of eight numbers does the work of the Counter. The last four bytes of the md5 are enough for the remainder of a division by 8.
package main

import (
	"crypto/md5"
	"encoding/binary"
	"fmt"
	"slices"
)

const machines = 8

//@ An assumed limit of one machine for this example.
const limit = 2000 // what one machine can take in a second

func machine(key string) uint32 {
	sum := md5.Sum([]byte(key))
	return binary.BigEndian.Uint32(sum[12:]) % machines
}

func main() {
	// writes in one second: 7,000 for ordinary channels, one each, and 3,000 for one channel with a famous match
	for _, pieces := range []int{1, 4, 16, 64} {
		load := make([]int, machines)
		for i := range 7000 {
			load[machine(fmt.Sprintf("channel-%d", i))]++
		}
		touched := map[uint32]bool{}
		for n := range 3000 {
			//@ The salt. Piece number n modulo pieces.
			m := machine(fmt.Sprintf("final#%d", n%pieces))
			load[m]++
			//@ On how many machines the pieces have landed.
			touched[m] = true
		}
		top, verdict := slices.Max(load), "fine    "
		if top > limit {
			verdict = "too much"
		}
		fmt.Printf("%3d pieces: fullest machine %5d writes %s reading the channel asks %d keys on %d machines\n",
			pieces, top, verdict, pieces, len(touched))
	}
}

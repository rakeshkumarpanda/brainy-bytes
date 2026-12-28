// 3.6 Partitioning and sharding
// Program "salt" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run salt.go.

package main

import (
	"crypto/md5"
	"encoding/binary"
	"fmt"
	"slices"
)

const machines = 8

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
			m := machine(fmt.Sprintf("final#%d", n%pieces))
			load[m]++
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

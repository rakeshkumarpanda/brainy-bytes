// 7.5 Several regions and disaster recovery
// Program "cells" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run cells.go.

// A bad release and a poisonous customer, with one big system and with ten cells.
package main

import (
	"crypto/sha256"
	"fmt"
	"math/big"
	"slices"
)

func cellOf(name string, cells int) int64 {
	hash := sha256.Sum256([]byte(name))
	number := new(big.Int).SetBytes(hash[:])
	return number.Mod(number, big.NewInt(int64(cells))).Int64()
}

func main() {
	var customers []string
	for i := 1; i <= 5000; i++ {
		customers = append(customers, fmt.Sprintf("shop-%d", i))
	}

	for _, cells := range []int{1, 10, 50} {
		size := make([]int, cells)
		for _, name := range customers {
			size[cellOf(name, cells)]++
		}
		hit := size[cellOf("shop-777", cells)]
		fmt.Printf("%2d cells: smallest %4d, largest %4d customers\n", cells, slices.Min(size), slices.Max(size))
		fmt.Printf("          shop-777 is poisonous and takes down %4d of 5000 = %.1f%%\n", hit, 100*float64(hit)/5000)
	}
}

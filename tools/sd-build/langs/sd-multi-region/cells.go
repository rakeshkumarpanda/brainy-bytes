//@note The hash is an array of 32 bytes. The type big.Int makes one large number of it, because it does not fit into an int.
// A bad release and a poisonous customer, with one big system and with ten cells.
package main

import (
	"crypto/sha256"
	"fmt"
	"math/big"
	"slices"
)

func cellOf(name string, cells int) int64 {
	//@ A hash turns the name into a large number that is always the same for this name.
	hash := sha256.Sum256([]byte(name))
	number := new(big.Int).SetBytes(hash[:])
	//@ The rest of the division by the number of cells is the number of the cell.
	return number.Mod(number, big.NewInt(int64(cells))).Int64()
}

func main() {
	//@ Five thousand customers with a name each.
	var customers []string
	for i := 1; i <= 5000; i++ {
		customers = append(customers, fmt.Sprintf("shop-%d", i))
	}

	for _, cells := range []int{1, 10, 50} {
		size := make([]int, cells)
		//@ We count how many customers each cell gets.
		for _, name := range customers {
			size[cellOf(name, cells)]++
		}
		hit := size[cellOf("shop-777", cells)]
		fmt.Printf("%2d cells: smallest %4d, largest %4d customers\n", cells, slices.Min(size), slices.Max(size))
		fmt.Printf("          shop-777 is poisonous and takes down %4d of 5000 = %.1f%%\n", hit, 100*float64(hit)/5000)
	}
}

//@note Go has no value for an empty place in a list of numbers, so a lost piece is the constant lost and shows up as -1 in the output. The inverse comes from Fermat's rule: modulo a prime p, the number to the power of p - 2 is its inverse.
// Erasure coding with numbers you can follow: 4 pieces of data, 2 extra pieces, and any 4 of the 6 are enough.
package main

import (
	"fmt"
	"math/bits"
	"slices"
)

const (
	p    = 257 // all sums are taken modulo this prime
	k, n = 4, 6
	lost = -1 // stands in the place of a piece that is gone
)

type point struct{ x, y int }

// mod is the remainder that is never negative.
func mod(number int) int {
	return (number%p + p) % p
}

func inverse(number int) int {
	result := 1
	for range p - 2 {
		result = mod(result * number)
	}
	return result
}

// at reads the one curve of degree k-1 through k points at position x (Lagrange).
func at(points []point, x int) int {
	total := 0
	for _, this := range points {
		top, bottom := 1, 1
		for _, other := range points {
			if other.x != this.x {
				//@ The formula of Lagrange: each known point gets a weight that depends only on the positions.
				top = mod(top * (x - other.x))
				bottom = mod(bottom * (this.x - other.x))
			}
		}
		//@ Division modulo a prime: multiply by the inverse.
		total += this.y * top * inverse(bottom)
	}
	return mod(total)
}

func encode(data string) []int {
	var points []point // positions 0 to 3 carry the data itself
	var pieces []int
	for x := range k {
		points = append(points, point{x, int(data[x])})
		pieces = append(pieces, int(data[x]))
	}
	for x := k; x < n; x++ {
		//@ Two more points on the same curve are the extra pieces.
		pieces = append(pieces, at(points, x))
	}
	return pieces
}

// repair calculates all pieces again, or returns nil when too few are left.
func repair(pieces []int) []int {
	var alive []point
	for x, y := range pieces {
		if y != lost && len(alive) < k {
			//@ It does not matter which four are left.
			alive = append(alive, point{x, y})
		}
	}
	if len(alive) < k {
		return nil
	}
	whole := make([]int, n)
	for x := range whole {
		whole[x] = at(alive, x)
	}
	return whole
}

// lose takes the pieces away whose bit is 1, so 0b10010 loses machines 1 and 4.
func lose(row []int, machines uint) []int {
	left := slices.Clone(row)
	for x := range left {
		if machines>>x&1 == 1 {
			left[x] = lost
		}
	}
	return left
}

func main() {
	text := "photo-01"
	var rows [][]int
	for i := 0; i < len(text); i += k {
		rows = append(rows, encode(text[i:i+k]))
	}
	for _, r := range rows {
		fmt.Println("data", r[:k], " extra", r[k:])
	}
	broken := lose(rows[0], 0b10010)
	fmt.Println("machines 1 and 4 are gone:", broken)
	fmt.Println("repaired:                 ", repair(broken))
	for count := 1; count <= 3; count++ {
		ways, good := 0, 0
		//@ Every possible combination of lost machines is tested. Each number below 2 to the power of n stands for one.
		for machines := range uint(1) << n {
			if bits.OnesCount(machines) != count {
				continue
			}
			ways++
			if !slices.ContainsFunc(rows, func(r []int) bool { return !slices.Equal(repair(lose(r, machines)), r) }) {
				good++
			}
		}
		fmt.Printf("%d machines lost: %d of %d cases repaired\n", count, good, ways)
	}
	fmt.Println("space:", float64(n)/k, "times the data, three copies need 3.0 times")
}

//@note An md5 has 128 bits, too many for a uint64. The function piece therefore takes the remainder byte by byte, as in a division on paper, and the result is the same.
// Six machines share 96 equal pieces of the ring. Who holds which key, and what moves when a seventh machine comes?
package main

import (
	"crypto/md5"
	"fmt"
	"math"
	"slices"
	"strings"
)

const pieces, copies = 96, 3

var names = []string{"A", "B", "C", "D", "E", "F"}
var owner []string // the machine of each piece

func piece(key string) int {
	rest := 0
	for _, b := range md5.Sum([]byte(key)) {
		rest = (rest*256 + int(b)) % pieces
	}
	return rest
}

func homes(p int) []string { // walk clockwise until three DIFFERENT machines are found
	var found []string
	for ; len(found) < copies; p++ {
		if name := owner[p%pieces]; !slices.Contains(found, name) {
			found = append(found, name)
		}
	}
	return found
}

func count(name string) int {
	n := 0
	for _, o := range owner {
		if o == name {
			n++
		}
	}
	return n
}

func main() {
	for p := range pieces {
		owner = append(owner, names[p%6]) // every machine starts with 16 pieces
	}
	for _, key := range []string{"cart:mia", "cart:tom", "cart:ana"} {
		fmt.Printf("%s is in piece %d with copies on [%s]\n", key, piece(key), strings.Join(homes(piece(key)), ", "))
	}

	for i := range pieces / 7 { // G takes one piece in turn from each of the others
		giver, p := names[i%6], i*7
		for owner[p%pieces] != giver {
			p++
		}
		owner[p%pieces] = "G"
	}
	var counts []string
	for _, name := range append(names, "G") {
		counts = append(counts, fmt.Sprintf("%s: %d", name, count(name)))
	}
	fmt.Printf("pieces now: {%s}\n", strings.Join(counts, ", "))
	fmt.Printf("the first copy moved for %.0f percent of the keys\n", math.Round(100*float64(count("G"))/pieces))
}

// 4.1 The trouble with distributed systems
// Program "generals" in Go, from the Brainy Bytes System Design subject.
// Run it with go run generals.go.

// Two generals talk through messengers who may be caught. Can any fixed number of letters make both sure?
package main

import (
	"fmt"
	"strings"
)

// play sends letter 1 from A to B, letter 2 back, and so on. The first caught letter ends the exchange.
// The answer says how many letters each general has received.
func play(letters, caught int) (a, b int) {
	for n := 1; n <= letters; n++ {
		if n == caught {
			break
		}
		if n%2 == 1 {
			b++
		} else {
			a++
		}
	}
	return a, b
}

// attack is the rule: attack if you have received every letter that you were waiting for.
func attack(letters, gotA, gotB int) (a, b bool) {
	return gotA == letters/2, gotB == (letters+1)/2
}

func main() {
	for _, letters := range []int{1, 2, 3, 4, 7} {
		var bad []string
		for caught := 1; caught <= letters; caught++ {
			gotA, gotB := play(letters, caught)
			a, b := attack(letters, gotA, gotB)
			if a == b {
				continue
			}
			alone := "B"
			if a {
				alone = "A"
			}
			bad = append(bad, fmt.Sprintf("letter %d caught: %s attacks alone", caught, alone))
		}
		fmt.Println(letters, "letters ->", strings.Join(bad, ", "))
	}
}

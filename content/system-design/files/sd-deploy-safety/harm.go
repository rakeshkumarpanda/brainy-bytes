// 7.3 Changing code and settings safely
// Program "harm" in Go, from the Brainy Bytes System Design subject.
// Run it with go run harm.go.

// How many bad answers does one faulty release cause? Only three numbers matter.
package main

import (
	"fmt"
	"math"
)

const (
	perSecond = 1000 // requests of the whole shop
	broken    = 0.10 // the fault hits one request in ten
)

// thousands writes 10000 as 10,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func bad(share float64, minutes int) string {
	answers := math.Round(float64(perSecond*60*minutes) * share * broken)
	return thousands(int(answers))
}

func main() {
	fmt.Printf("everybody at once, noticed and undone in 30 min: %9s\n", bad(1.00, 30))
	fmt.Printf("everybody at once, noticed and undone in 5 min : %9s\n", bad(1.00, 5))
	fmt.Printf("5 percent first,   noticed and undone in 30 min: %9s\n", bad(0.05, 30))
	fmt.Printf("5 percent first,   noticed and undone in 5 min : %9s\n", bad(0.05, 5))

	fmt.Println("changes  chance that all are fine  pairs that may be the reason")
	for _, changes := range []int{1, 3, 10, 30} {
		fine := math.Pow(0.98, float64(changes)) // we assume that 2 percent of all changes are faulty
		fmt.Printf("%7d  %23.0f%%  %28d\n", changes, 100*fine, changes*(changes-1)/2)
	}
}

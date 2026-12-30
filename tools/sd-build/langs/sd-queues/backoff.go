//@varies The random numbers of Go are others than those of Python, so the pauses in the last column are not the ones that the text names. The doubled wait is the same, and here too the three pauses before the fifth try lie between 15 and 27 seconds.
// How long to wait before the next try: fixed, doubled, and doubled with full jitter.
package main

import (
	"fmt"
	"math/rand"
	"strings"
)

const base, limit = 2, 60 // seconds, the limit is the cap

func doubled(attempt int) int {
	pause := base << attempt // base times 2 to the power of attempt
	if pause > limit {
		return limit
	}
	return pause
}

func main() {
	random := rand.New(rand.NewSource(48))
	fmt.Println("try   doubled wait   three messages with full jitter")
	for attempt := range 7 {
		var waits []string
		for range 3 {
			waits = append(waits, fmt.Sprintf("%.1f", random.Float64()*float64(doubled(attempt))))
		}
		fmt.Printf("%3d   %6d s        [%s]\n", attempt+1, doubled(attempt), strings.Join(waits, ", "))
	}
}

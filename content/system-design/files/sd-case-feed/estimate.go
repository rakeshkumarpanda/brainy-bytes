// 8.2 News feed and notifications
// Program "estimate" in Go, from the Brainy Bytes System Design subject.
// Run it with go run estimate.go.

// The feed in numbers: is it cheaper to deliver every post or to collect at every reading?
package main

import (
	"fmt"
	"math"
)

const (
	people    = 100_000_000 // open the app on a normal day
	opens     = 10          // feeds opened by each of them per day
	posts     = 20_000_000  // new posts per day
	followers = 200         // on average
	follows   = 200
	day       = 86_400
)

// thousands writes 11574 as 11,574.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func line(name string, perSecond float64) {
	whole := func(x float64) string { return thousands(int(math.Round(x))) }
	fmt.Printf("%-17s %12s per second, %12s in the busy hour\n", name, whole(perSecond), whole(perSecond*5))
}

func main() {
	reads := float64(people*opens) / day
	writes := float64(posts) / day
	deliver := writes * followers
	collect := reads * follows
	line("feeds opened", reads)
	line("new posts", writes)
	line("deliver: writes", deliver)
	line("collect: looks", collect)
	fmt.Printf("collecting is %.0f times as much work\n", collect/deliver)
	fmt.Printf("stored feeds      %.2f TB for 800 entries of 16 bytes each\n", float64(people*800*16)/1e12)
}

// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Program "storm" in Go, from the Brainy Bytes System Design subject.
// Run it with go run storm.go.

// A gateway with 60,000 open lines stops. How many clients knock in each second?
package main

import (
	"fmt"
	"math/rand/v2"
	"slices"
)

const clients = 60_000

var random = rand.New(rand.NewPCG(7, 7))

// worstSecond lets each client wait a random time before it comes back.
func worstSecond(spread int) int {
	seconds := make([]int, spread)
	for range clients {
		seconds[int(random.Float64()*float64(spread))]++
	}
	return slices.Max(seconds)
}

// thousands writes 10000 as 10,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	fmt.Println("all at once:      ", thousands(clients), "in the first second")
	for _, spread := range []int{5, 30, 120} {
		fmt.Printf("spread over %3d s: %6s in the worst second, on average %s\n", spread, thousands(worstSecond(spread)), thousands(clients/spread))
	}
	logins := 2_000 // what the login service can take in a second
	fmt.Println("time the login service needs in any case:", clients/logins, "s")
}

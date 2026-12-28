// 2.2 Caching patterns and failures
// Program "xfetch" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run xfetch.go.

// Renewing early by chance. Each reader throws a die, and the closer the end, the more likely it renews.
package main

import (
	"fmt"
	"math"
	"math/rand/v2"
)

const (
	delta     = 0.5
	perSecond = 100 // readers per second
)

var random = rand.New(rand.NewPCG(4, 4))

func firstRenewal(beta float64) float64 {
	t := -10.0 // seconds before the expiry at 0
	for t < 0 {
		if t-delta*beta*math.Log(random.Float64()) >= 0 {
			return -t
		}
		t += 1.0 / perSecond
	}
	return 0
}

func main() {
	for _, beta := range []float64{0.5, 1, 2} {
		sum, late := 0.0, 0
		for range 500 {
			early := firstRenewal(beta)
			sum += early
			if early < delta {
				late++
			}
		}
		fmt.Printf("beta %v: first renewal %.1f s before the end on average, too late in %.0f%% of the cases\n",
			beta, sum/500, 100*float64(late)/500)
	}
}

// 7.6 Containers and Kubernetes from zero
// Program "hpa" in Go, from the Brainy Bytes System Design subject.
// Run it with go run hpa.go.

// The rule of the Horizontal Pod Autoscaler, minute by minute. Each pod uses 1 percent of its request for each request per second.
package main

import (
	"fmt"
	"math"
)

const (
	target  = 60.0 // percent of the requested processor time
	lowest  = 2
	highest = 20
)

func main() {
	pods := 3
	traffic := []int{150, 180, 190, 420, 900, 900, 400, 120} // requests per second in each minute

	for minute, rps := range traffic {
		use := float64(rps) / float64(pods) // average percent for each pod
		ratio := use / target
		want := pods
		if math.Abs(ratio-1) > 0.1 {
			want = int(math.Ceil(float64(pods) * ratio))
		}
		want = max(lowest, min(highest, want))
		fmt.Printf("minute %d: %4d per second, %2d pods at %4.0f%%, ratio %4.2f, next: %2d pods\n", minute, rps, pods, use, ratio, want)
		pods = want
	}
}

// 8.3 Chat and presence
// Program "estimate" in Go, from the Brainy Bytes System Design subject.
// Run it with go run estimate.go.

// Chat in numbers: asking all the time against keeping a line open.
package main

import (
	"fmt"
	"math"
)

const (
	people   = 100_000_000 // write or read on a normal day
	online   = 20_000_000  // have the app open at the same moment in the evening
	messages = 40          // sent by each person per day
	day      = 86_400
)

// whole writes 231481.48 as 231,481.
func whole(x float64) string {
	n := int(math.Round(x))
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", whole(float64(n/1000)), n%1000)
}

func main() {
	polls := float64(online) / 2                 // everybody asks every 2 seconds
	sent := float64(people) * messages / day * 5 // busy hour
	fmt.Printf("questions by polling  %12s per second, %s app servers\n", whole(polls), whole(polls/3000))
	fmt.Printf("messages              %12s per second in the busy hour\n", whole(sent))
	fmt.Printf("questions without any news: %.1f%%\n", 100*(1-sent/polls))
	fmt.Printf("open lines            %12s on %s gateways of 100,000 lines\n", whole(online), whole(online/100_000))
	fmt.Printf("signs of life         %12s per second, one per line every 30 seconds\n", whole(online/30.0))
	size := float64(people) * messages * 200
	fmt.Printf("text per day          %.1f TB, per year with 3 copies %s TB\n", size/1e12, whole(size*365*3/1e12))
}

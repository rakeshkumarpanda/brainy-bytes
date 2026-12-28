// 8.1 URL shortener and pastebin
// Program "estimate" in Go, from the Brainy Bytes System Design subject.
// Run it with go run estimate.go.

// The shortener in numbers. Everything in the first block is an assumption that you should say aloud.
package main

import (
	"fmt"
	"math"
)

const (
	newLinksAMonth = 100_000_000
	clicksPerLink  = 100
	bytesPerLink   = 500
	years          = 5
)

const day = 86_400

// whole writes 19290.1 as 19,290.
func whole(x float64) string {
	n := int(math.Round(x))
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", whole(float64(n/1000)), n%1000)
}

func main() {
	writes := float64(newLinksAMonth) / (30 * day)
	reads := writes * clicksPerLink
	links := float64(newLinksAMonth * 12 * years)
	fmt.Printf("new links   %8s per second\n", whole(writes))
	fmt.Printf("clicks      %8s per second, %s in the busy hour\n", whole(reads), whole(reads*5))
	fmt.Printf("links kept  %8s billion after %d years, %.0f TB\n", whole(links/1e9), years, links*bytesPerLink/1e12)
	fmt.Println()
	fmt.Println("length   possible codes   used after five years   one guess in ... is right")
	for _, length := range []int{5, 6, 7, 8, 11} {
		codes := math.Pow(62, float64(length))
		used := links / codes
		guess := "every one"
		if used < 1 {
			guess = whole(1 / used)
		}
		fmt.Printf("%6d   %14.2e   %20.4f%%   %s\n", length, codes, 100*min(used, 1), guess)
	}
}

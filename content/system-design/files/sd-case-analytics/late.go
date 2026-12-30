// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "late" in Go, from the Brainy Bytes System Design subject.
// Run it with go run late.go.

// Clicks of one ad: when it happened and when it reached us, in seconds. Minutes are closed, late clicks go aside.
package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
)

const wait = 15 // seconds that we wait after the end of a minute

type click struct{ happened, arrived int }

func show(counts map[int]int) string {
	var parts []string
	for _, minute := range slices.Sorted(maps.Keys(counts)) {
		parts = append(parts, fmt.Sprintf("%d: %d", minute, counts[minute]))
	}
	return "{" + strings.Join(parts, ", ") + "}"
}

func main() {
	clicks := []click{{5, 6}, {31, 33}, {58, 61}, {64, 65}, {55, 72}, {90, 91}, {40, 200}, {130, 131}, {118, 140}}
	slices.SortFunc(clicks, func(a, b click) int { return a.arrived - b.arrived })

	live := map[int]int{} // minute -> clicks
	var late []click
	var texts []string
	for _, c := range clicks {
		minute := c.happened / 60
		if c.arrived <= (minute+1)*60+wait {
			live[minute]++ // the minute was still open
		} else {
			late = append(late, c)
			texts = append(texts, fmt.Sprintf("(%d, %d)", minute, c.arrived))
		}
	}
	fmt.Println("shown on the screen:", show(live))
	fmt.Println("came too late:      ", "["+strings.Join(texts, ", ")+"]")

	bill := maps.Clone(live)
	for _, c := range late { // the nightly count reads everything again
		bill[c.happened/60]++
	}
	fmt.Println("on the bill:        ", show(bill))
	correction := map[int]int{}
	for minute, count := range bill {
		if count != live[minute] {
			correction[minute] = count - live[minute]
		}
	}
	fmt.Println("correction:         ", show(correction))
}

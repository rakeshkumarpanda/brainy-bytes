// 5.4 Batch and stream processing
// Program "windows" in Go, from the Brainy Bytes System Design subject.
// Run it with go run windows.go.

package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
)

type sale struct {
	happened, arrived string
	rupees            int
}

var sales = []sale{
	{"10:01", "10:01", 5}, {"10:03", "10:04", 7}, {"10:04", "10:12", 9}, // the third came late
	{"10:06", "10:07", 3}, {"10:11", "10:13", 4}, {"10:13", "10:13", 6},
}

func happened(s sale) string { return s.happened }
func arrived(s sale) string  { return s.arrived }

func minutes(clock string) int {
	var h, m int
	if _, err := fmt.Sscanf(clock, "%d:%d", &h, &m); err != nil {
		panic(err)
	}
	return h*60 + m
}

func clock(m int) string {
	return fmt.Sprintf("%d:%02d", m/60, m%60)
}

func tumbling(t, size int) []int {
	start := t - t%size
	return []int{start}
}

func sliding(t, size, slide int) (starts []int) {
	for start := t - t%slide; start > t-size; start -= slide {
		starts = append(starts, start)
	}
	return starts
}

func count(which func(sale) string, windows func(t int) []int) string {
	total := map[int]int{}
	for _, s := range sales {
		for _, start := range windows(minutes(which(s))) {
			total[start] += s.rupees
		}
	}
	var parts []string
	for _, start := range slices.Sorted(maps.Keys(total)) {
		parts = append(parts, fmt.Sprint(clock(start), " ", total[start]))
	}
	return strings.Join(parts, "  ")
}

// sessions finds the visits. A session ends when nothing happens for longer than the gap.
func sessions(gap int) string {
	type session struct{ from, to, rupees int }
	var found []session
	inOrder := slices.Clone(sales)
	slices.SortFunc(inOrder, func(a, b sale) int { return minutes(a.happened) - minutes(b.happened) })
	for _, s := range inOrder {
		t := minutes(s.happened)
		if last := len(found) - 1; last >= 0 && t-found[last].to <= gap {
			found[last].to = t
			found[last].rupees += s.rupees
		} else {
			found = append(found, session{t, t, s.rupees})
		}
	}
	var parts []string
	for _, s := range found {
		parts = append(parts, fmt.Sprintf("%s to %s %d", clock(s.from), clock(s.to), s.rupees))
	}
	return strings.Join(parts, "  ")
}

func main() {
	fmt.Println("5 minutes, by arrival:   ", count(arrived, func(t int) []int { return tumbling(t, 5) }))
	fmt.Println("5 minutes, by event time:", count(happened, func(t int) []int { return tumbling(t, 5) }))
	fmt.Println("10 minutes, every 5:     ", count(happened, func(t int) []int { return sliding(t, 10, 5) }))
	fmt.Println("sessions, gap 2 minutes: ", sessions(2))
}

//@note A small struct holds one score. Go compares two structs by their fields, so slices.Contains finds a score without extra code. The promises stand in a slice and not in a map, because a map in Go has no order.
// The score of one football match, written goal by goal. Which answers may a reader get, and from which guarantee?
package main

import (
	"fmt"
	"slices"
	"strings"
)

type score struct{ home, away int }

func join(scores []score, between string) string {
	var parts []string
	for _, s := range scores {
		parts = append(parts, fmt.Sprintf("%d:%d", s.home, s.away))
	}
	return strings.Join(parts, between)
}

func main() {
	goals := []string{"home", "away", "home", "home", "away"}
	history := []score{{0, 0}}
	for _, team := range goals {
		next := history[len(history)-1]
		if team == "home" {
			next.home++
		} else {
			next.away++
		}
		history = append(history, next)
	}
	fmt.Println("the true history:", join(history, "  "))

	now := len(history) - 1
	seen := 4 // this reader has already seen the state after goal 4
	var anyMix []score
	//@ Every number of the home team can meet every number of the away team.
	for home := 0; home <= history[now].home; home++ {
		for away := 0; away <= history[now].away; away++ {
			anyMix = append(anyMix, score{home, away})
		}
	}

	allowed := []struct {
		name   string
		scores []score
	}{
		{"strong", history[now:]},
		{"at most 2 behind", history[now-2:]},
		{"monotonic", history[seen:]},
		{"prefix", history},
		{"eventual", anyMix},
	}
	for _, a := range allowed {
		fmt.Printf("%-17s %2d possible: %s\n", a.name, len(a.scores), join(a.scores, " "))
	}
	var never []score
	for _, s := range anyMix {
		if !slices.Contains(history, s) {
			never = append(never, s)
		}
	}
	fmt.Println("scores that never existed:", join(never, " "))
}

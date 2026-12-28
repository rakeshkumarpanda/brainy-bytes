// 7.3 Changing code and settings safely
// Program "waves" in Go, from the Brainy Bytes System Design subject.
// Run it with go run waves.go.

// A release walks through 24 cells. How many people meet a fault that shows itself only after some hours?
package main

import (
	"fmt"
	"math"
)

const cells = 24

type plan struct {
	name            string
	waves           []int
	firstBake, bake int
}

// walk says how many cells were reached and after how many hours, until we stop or until the journey is over.
func (p plan) walk(showsAfter int) (reached, hours int) {
	clock := 0
	for i, size := range p.waves {
		reached += size
		wait := p.bake
		if i == 0 {
			wait = p.firstBake
		}
		if clock+wait >= showsAfter { // the first cell has been running since hour 0
			return reached, showsAfter
		}
		clock += wait
	}
	return reached, clock
}

func main() {
	steps := []int{1, 1, 2, 4, 8, 8}
	plans := []plan{
		{"all cells at once     ", []int{24}, 0, 0},
		{"waves, 1 h between    ", steps, 1, 1},
		{"waves, 12 h then 4 h  ", steps, 12, 4},
	}
	fmt.Println("plan                    journey   fault shows after:  1 h      6 h      20 h")
	for _, p := range plans {
		_, journey := p.walk(math.MaxInt)
		fmt.Printf("%s  %4d h                   ", p.name, journey)
		for _, hours := range []int{1, 6, 20} {
			reached, _ := p.walk(hours)
			fmt.Printf("   %3d/%d", reached, cells)
		}
		fmt.Println()
	}
}

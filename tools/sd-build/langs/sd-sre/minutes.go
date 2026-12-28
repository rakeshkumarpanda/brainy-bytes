//@note A Go map is changed in place, so the function with copies it with maps.Clone before it tries another value. Go has no default values for parameters, so show takes the number of faults every time.
// Four faults a month. Where do the minutes go, and which habit gives the most back?
package main

import (
	"fmt"
	"maps"
)

const month = 30 * 24 * 60

func show(name string, stages map[string]int, faults int) {
	each := 0
	for _, minutes := range stages {
		each += minutes
	}
	lost := faults * each
	available := 100 * (1 - float64(lost)/month)
	fmt.Printf("%-34s %3d min each, %3d a month, available %.3f%%\n", name, each, lost, available)
}

// with returns a copy of the stages in which one of them takes another time.
func with(stages map[string]int, stage string, minutes int) map[string]int {
	changed := maps.Clone(stages)
	changed[stage] = minutes
	return changed
}

func main() {
	faults := 4
	stages := map[string]int{"notice": 12, "answer": 8, "find the cause": 35, "repair": 15} // minutes of a usual fault

	show("today", stages, faults)
	show("half as many faults", stages, 2)
	show("a good alarm", with(stages, "notice", 2), faults)
	firstRepair := map[string]int{"notice": 12, "answer": 8, "take the change back": 6}
	show("undo first, search later", firstRepair, faults)
	show("both habits", with(firstRepair, "notice", 2), faults)
}

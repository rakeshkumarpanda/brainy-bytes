// @note Python stops a generator in the middle to play the power failure. Here every step is a function in a slice, and the power fails after the first n of them.
// Two transfers between accounts, and a power failure at every possible moment.
package main

import (
	"fmt"
	"strings"
)

type line struct {
	tx     int
	page   string
	value  int
	commit bool
}

var pages = []string{"a", "b"}

// what the accounts a and b hold after 0, 1 and 2 transfers
var want = []string{"(5, 3)", "(4, 4)", "(1, 7)"}

func run(crashAfter int, useLog bool) (ok bool, now string) {
	memory := map[string]int{"a": 5, "b": 3}
	disk := map[string]int{"a": 5, "b": 3} // the pages in their places
	var log []line                         // log on disk
	answered := 0                          // how many transfers were confirmed to the customer

	var steps []func()
	for i, change := range []map[string]int{{"a": 4, "b": 4}, {"a": 1, "b": 7}} {
		tx := i + 1
		for _, page := range pages {
			steps = append(steps,
				func() { log = append(log, line{tx: tx, page: page, value: change[page]}) },
				func() { memory[page] = change[page] })
		}
		if !useLog { // without a log the pages must go out before we answer
			for _, page := range pages {
				steps = append(steps, func() { disk[page] = memory[page] })
			}
		}
		steps = append(steps,
			func() { log = append(log, line{tx: tx, commit: true}) },
			func() { answered = tx })
	}
	for _, page := range pages { // with a log the pages may go out much later
		steps = append(steps, func() { disk[page] = memory[page] })
	}

	for _, step := range steps[:min(crashAfter, len(steps))] {
		step()
	}
	// the power fails, memory is lost
	if useLog {
		done := map[int]bool{}
		for _, l := range log {
			if l.commit {
				done[l.tx] = true
			}
		}
		for _, l := range log { // recovery: repeat what was committed
			if done[l.tx] && !l.commit {
				disk[l.page] = l.value
			}
		}
	}
	now = fmt.Sprintf("(%d, %d)", disk["a"], disk["b"])
	for _, whole := range want[answered:] { // no transfer is half done, and nothing is lost that was confirmed
		if now == whole {
			return true, now
		}
	}
	return false, now
}

func main() {
	for _, useLog := range []bool{false, true} {
		var bad []string
		for n := 1; n <= 16; n++ {
			if ok, now := run(n, useLog); !ok {
				bad = append(bad, fmt.Sprintf("(%d, %s)", n, now))
			}
		}
		label := "no log:  "
		if useLog {
			label = "with log:"
		}
		fmt.Printf("%s %d of 16 moments are bad [%s]\n", label, len(bad), strings.Join(bad, ", "))
	}
}

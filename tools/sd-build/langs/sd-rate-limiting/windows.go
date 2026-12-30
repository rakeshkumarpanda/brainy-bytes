//@note Each rule is a function that returns another function, and the inner one remembers its counters between two calls. These counters are what the text calls state.
// The same requests under three rules. The limit is 5 requests per 60 seconds.
package main

import "fmt"

const limit, window = 5, 60

type rule func(t int) bool

func fixed() rule {
	count := map[int]int{} // one number for each minute
	return func(t int) bool {
		slot := t / window // the number of the current minute
		count[slot]++
		return count[slot] <= limit
	}
}

func log() rule {
	var times []int // one time for each request
	return func(t int) bool {
		for len(times) > 0 && times[0] <= t-window { // forget what is older than 60 seconds
			times = times[1:]
		}
		if len(times) >= limit {
			return false
		}
		times = append(times, t)
		return true
	}
}

func twoCounters() rule {
	count := map[int]int{}
	return func(t int) bool {
		slot, inside := t/window, t%window
		share := float64(window-inside) / window // how much of the last minute still counts
		estimate := float64(count[slot-1])*share + float64(count[slot])
		if estimate >= limit {
			return false
		}
		count[slot]++
		return true
	}
}

func main() {
	arrivals := []int{50, 52, 54, 56, 58, 61, 63, 65, 67, 69, 112, 118} // seconds
	fmt.Print("second       ")
	for _, t := range arrivals {
		fmt.Printf(" %3d", t)
	}
	fmt.Println()
	names := []string{"fixed", "log", "two_counters"}
	for i, allow := range []rule{fixed(), log(), twoCounters()} {
		fmt.Printf("%-13s", names[i])
		for _, t := range arrivals {
			mark := "."
			if allow(t) {
				mark = "+"
			}
			fmt.Printf(" %3s", mark)
		}
		fmt.Println()
	}
}

// 2.6 Rate limiting and load shedding
// Program "shed" in Go, from the Brainy Bytes System Design subject.
// Run it with go run shed.go.

// A server that can do 100 requests per second. Three kinds of requests, and the load grows.
package main

import (
	"fmt"
	"math"
)

const capacity = 100

type kind struct {
	name     string
	requests int
}

func blind(load []kind) []int {
	total := 0
	for _, k := range load {
		total += k.requests
	}
	share := min(1, float64(capacity)/float64(total)) // everybody loses the same part
	var served []int
	for _, k := range load {
		served = append(served, int(math.Round(float64(k.requests)*share)))
	}
	return served
}

func byImportance(load []kind) []int {
	left := capacity
	var served []int
	for _, k := range load { // the list is sorted, the most important first
		now := min(k.requests, left)
		served = append(served, now)
		left -= now
	}
	return served
}

// show writes a list with commas.
func show(numbers []int) string {
	return fmt.Sprintf("[%d, %d, %d]", numbers[0], numbers[1], numbers[2])
}

func main() {
	kinds := []kind{{"pay", 20}, {"browse", 50}, {"report", 30}} // requests per second on a normal day
	fmt.Println("load   wanted pay/browse/report   refuse blindly   refuse the least important")
	for _, times := range []float64{1, 1.5, 2, 4} {
		var load []kind
		var wanted []int
		for _, k := range kinds {
			n := int(math.Round(float64(k.requests) * times))
			load = append(load, kind{k.name, n})
			wanted = append(wanted, n)
		}
		fmt.Printf("x%-4v  %-26s %-16s %s\n", times, show(wanted), show(blind(load)), show(byImportance(load)))
	}
}

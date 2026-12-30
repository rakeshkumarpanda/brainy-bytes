// 6.7 Resilience: when the neighbours are in trouble
// Program "zones" in Go, from the Brainy Bytes System Design subject.
// Run it with go run zones.go.

// How much must run so that one zone may fail and nobody has to react?
package main

import (
	"fmt"
	"math"
)

func main() {
	const needed = 60.0 // servers for the busiest hour
	fmt.Println("zones   per zone   in all   extra   load on a normal busy day")
	for _, zones := range []float64{2, 3, 4, 6} {
		perZone := math.Ceil(needed / (zones - 1))
		total := perZone * zones
		fmt.Printf("%5.0f %10.0f %8.0f %6.0f%% %11.0f%%\n", zones, perZone, total, 100*(total/needed-1), 100*needed/total)
	}
}

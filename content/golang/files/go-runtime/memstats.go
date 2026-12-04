package main

import (
	"fmt"
	"runtime"
)

var keep [][]byte

func main() {
	var before, after runtime.MemStats
	runtime.ReadMemStats(&before)

	for i := 0; i < 200; i++ {
		b := make([]byte, 1<<20)
		if i%50 == 0 {
			keep = append(keep, b)
		}
	}
	runtime.ReadMemStats(&after)

	allocated := (after.TotalAlloc - before.TotalAlloc) >> 20
	fmt.Println("allocated about", allocated, "MB")
	fmt.Println("GC cycles ran:", after.NumGC > before.NumGC)
	fmt.Println("kept slices:", len(keep))
}

// 1.3 Latency numbers, percentiles and estimation
// Program "estimate" in Go, from the Brainy Bytes System Design subject.
// Run it with go run estimate.go.

// Back of the envelope for a photo sharing app. Round hard, write every input next to the answer.
package main

import (
	"fmt"
	"math"
)

// thousands rounds a number and writes 10000 as 10,000.
func thousands(n float64) string {
	whole := int(math.Round(n))
	if whole < 1000 {
		return fmt.Sprint(whole)
	}
	return fmt.Sprintf("%s,%03d", thousands(float64(whole/1000)), whole%1000)
}

func main() {
	dau := 50_000_000.0    // daily active users
	uploadsEach := 2.0     // photos uploaded per user per day
	viewsPerUpload := 20.0 // each photo is viewed this many times
	photoKB := 200.0       // average stored size
	peak := 3.0            // the busiest hour is about 3 times the average
	years := 5.0
	copies := 3.0 // stored three times for safety

	uploadsDay := dau * uploadsEach
	writeQPS := uploadsDay / 86_400
	readQPS := writeQPS * viewsPerUpload
	storageYear := uploadsDay * photoKB * 1_000 * 365 * copies
	egress := readQPS * peak * photoKB * 1_000

	fmt.Println("uploads a day     ", thousands(uploadsDay))
	fmt.Printf("writes per second  %s average, %s at peak\n", thousands(writeQPS), thousands(writeQPS*peak))
	fmt.Printf("reads per second   %s average, %s at peak\n", thousands(readQPS), thousands(readQPS*peak))
	fmt.Printf("storage a year     %.1f PB with %.0f copies\n", storageYear/1e15, copies)
	fmt.Printf("storage in %.0f years %.0f PB\n", years, storageYear*years/1e15)
	fmt.Printf("peak egress        %.0f Gbit/s\n", egress*8/1e9)
}

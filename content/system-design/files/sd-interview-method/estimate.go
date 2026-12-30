// 1.5 The design interview method
// Program "estimate" in Go, from the Brainy Bytes System Design subject.
// Run it with go run estimate.go.

// Parcel tracking: from parcels a day to the numbers that shape the design.
package main

import (
	"fmt"
	"math"
)

// show rounds a number and writes 4166.7 as 4,167.
func show(x float64) string {
	return thousands(int(math.Round(x)))
}

func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	parcelsADay := 10_000_000.0
	scansPerParcel := 12.0
	looksPerParcel := 4.0
	bytesPerScan := 200.0
	keepDays := 90.0
	copies := 3.0
	const day = 86_400

	scans := parcelsADay * scansPerParcel
	looks := parcelsADay * looksPerParcel
	terabytes := scans * bytesPerScan * keepDays / 1e12
	fmt.Printf("scans a day         %12s\n", show(scans))
	fmt.Printf("writes a second     %12s on average\n", show(scans/day))
	fmt.Printf("writes in the peak  %12s when half of them come in 4 hours\n", show(scans/2/(4*3600)))
	fmt.Printf("reads a second      %12s on average\n", show(looks/day))
	fmt.Printf("reads in the peak   %12s at five times the average\n", show(looks/day*5))
	fmt.Printf("new data a day      %12s GB\n", show(scans*bytesPerScan/1e9))
	fmt.Printf("data for %.0f days    %12.2f TB, with %.0f copies %.1f TB\n", keepDays, terabytes, copies, terabytes*copies)
}

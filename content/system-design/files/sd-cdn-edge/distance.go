// 2.3 CDNs and the edge
// Program "distance" in Go, from the Brainy Bytes System Design subject.
// Run it with go run distance.go.

// The least time that light in a glass fibre needs, there and back. Nothing can beat these numbers.
package main

import "fmt"

// thousands writes 6000 as 6,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	kmPerMs := 200.0 // light in glass travels about 200,000 km in a second
	roundTrips := 3  // TCP, TLS 1.3 and the request itself

	places := []struct {
		name string
		km   int
	}{{"same city", 50}, {"next country", 800}, {"across an ocean", 6000}, {"other side of the world", 17000}}
	for _, place := range places {
		rtt := 2 * float64(place.km) / kmPerMs
		first := rtt * float64(roundTrips)
		fmt.Printf("%-24s %6s km   round trip %6.1f ms   first byte %6.1f ms\n", place.name, thousands(place.km), rtt, first)
	}
}

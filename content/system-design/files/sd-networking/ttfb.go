// 1.2 Networking that changes designs
// Program "ttfb" in Go, from the Brainy Bytes System Design subject.
// Run it with go run ttfb.go.

// Round trips before the first byte, for four protocol stacks.
// Change rtt to your own: 10 ms in one city, 80 ms across a continent, 200 ms across the world.
package main

import "fmt"

func main() {
	rtt := 100     // ms
	serverMs := 20 // time the server spends on the request

	stacks := []struct {
		name           string
		handshakeTrips int
	}{
		{"HTTP/2, TCP + TLS 1.2", 3}, // TCP 1, TLS 1.2 2
		{"HTTP/2, TCP + TLS 1.3", 2}, // TCP 1, TLS 1.3 1
		{"HTTP/3, QUIC new", 1},      // transport and TLS 1.3 together
		{"HTTP/3, QUIC 0-RTT", 0},    // the request rides in the first flight
	}
	for _, stack := range stacks {
		trips := stack.handshakeTrips + 1 // plus the request and its reply
		fmt.Printf("%-24s %d round trips -> first byte after %d ms\n", stack.name, trips, trips*rtt+serverMs)
	}
}

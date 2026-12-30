// 1.2 Networking that changes designs
// Program "hol" in Go, from the Brainy Bytes System Design subject.
// Run it with go run hol.go.

// One lost packet. Packets of three files are mixed on the wire: h1 c1 j1 h2 c2 j2 ...
// Packet h1 is lost, and its second copy arrives some moments later. When can each file be read?
package main

import (
	"fmt"
	"strings"
)

const delay = 10

var wire = strings.Fields("h1 c1 j1 h2 c2 j2 h3 c3 j3")
var arrive = map[string]int{}

func readyTCP(file string) int {
	// TCP hands bytes over strictly in order, so a packet waits for every earlier packet
	soFar, ready := 0, 0
	for _, packet := range wire {
		if arrive[packet] > soFar {
			soFar = arrive[packet]
		}
		if strings.HasPrefix(packet, file) {
			ready = soFar
		}
	}
	return ready
}

func readyQUIC(file string) int {
	// QUIC keeps each stream in order on its own
	ready := 0
	for _, packet := range wire {
		if strings.HasPrefix(packet, file) && arrive[packet] > ready {
			ready = arrive[packet]
		}
	}
	return ready
}

func main() {
	for i, packet := range wire {
		arrive[packet] = i + 1
	}
	arrive["h1"] += delay // lost, sent again

	for _, name := range []string{"HTML", "CSS", "JS"} {
		file := strings.ToLower(name[:1])
		fmt.Printf("%-4s HTTP/2 over TCP ready at %d,  HTTP/3 over QUIC ready at %d\n", name, readyTCP(file), readyQUIC(file))
	}
}

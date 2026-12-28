// 1.1 What happens when you open a link
// Program "journey" in Go, from the Brainy Bytes System Design subject.
// Run it with go run journey.go.

// One request, hop by hop. Change the numbers and see where the time goes.
package main

import "fmt"

type hop struct {
	name    string
	ms      float64
	network bool
}

func main() {
	rtt := 40.0        // ms for one round trip between you and the server
	dnsCached := false // does the browser already know the address
	reuse := false     // is a connection to the server already open
	cacheHit := false  // is the answer already in the cache

	var hops []hop
	if !dnsCached {
		hops = append(hops, hop{"DNS lookup", rtt + 20, true})
	}
	if !reuse {
		hops = append(hops, hop{"TCP connect", rtt, true})
		hops = append(hops, hop{"TLS 1.3 handshake", rtt, true})
	}
	hops = append(hops, hop{"request travels out", rtt / 2, true})
	hops = append(hops, hop{"load balancer and app code", 6, false})
	hops = append(hops, hop{"cache lookup", 1, false})
	if !cacheHit {
		hops = append(hops, hop{"database query", 10, false})
	}
	hops = append(hops, hop{"response travels back", rtt / 2, true})

	total, network := 0.0, 0.0
	for _, h := range hops {
		total += h.ms
		if h.network {
			network += h.ms
		}
		fmt.Printf("%-28s %5.0f ms   running total %5.0f ms\n", h.name, h.ms, total)
	}
	fmt.Printf("network share %.0f%% of %.0f ms\n", 100*network/total, total)
}

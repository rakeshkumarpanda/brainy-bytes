// 1.2 Networking that changes designs
// Program "dnscache" in Go, from the Brainy Bytes System Design subject.
// Run it with go run dnscache.go.

// A resolver with a cache. Each lookup is (minute, name). The TTL says how long an answer may be kept.
package main

import "fmt"

type lookup struct {
	minute int
	name   string
}

func main() {
	ttl := 5 // minutes
	lookups := []lookup{
		{0, "shop.example"}, {1, "shop.example"}, {3, "img.example"}, {4, "shop.example"},
		{6, "shop.example"}, {7, "img.example"}, {12, "shop.example"},
	}

	cache := map[string]int{} // name -> minute the cached answer expires
	upstream := 0
	for _, look := range lookups {
		expires, ok := cache[look.name]
		if ok && look.minute < expires {
			fmt.Printf("minute %2d %-13s from cache (expires at %d)\n", look.minute, look.name, expires)
		} else {
			upstream++
			cache[look.name] = look.minute + ttl
			fmt.Printf("minute %2d %-13s asked the authoritative server\n", look.minute, look.name)
		}
	}
	fmt.Printf("%d of %d lookups left the resolver\n", upstream, len(lookups))
}

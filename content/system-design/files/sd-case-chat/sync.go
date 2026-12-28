// 8.3 Chat and presence
// Program "sync" in Go, from the Brainy Bytes System Design subject.
// Run it with go run sync.go.

// A phone comes back after three weeks. What does it load?
package main

import "fmt"

type chat struct {
	name          string
	server, phone int // the last number on the server and on the phone
}

func main() {
	const page = 30
	var chats []chat
	for n := 1; n <= 40; n++ {
		last, missed := 120+35*n, 0
		if n > 30 {
			missed = 400
		} else if n > 20 {
			missed = 3
		}
		chats = append(chats, chat{fmt.Sprintf("chat%d", n), last, last - missed})
	}

	changed, everything, first := 0, 0, 0
	for _, c := range chats {
		if missed := c.server - c.phone; missed > 0 {
			changed++
			everything += missed
			first += min(page, missed)
		}
	}
	fmt.Printf("%d chats, %d of them have news\n", len(chats), changed)
	fmt.Printf("everything that was missed: %d,%03d messages\n", everything/1000, everything%1000)
	fmt.Printf("last page of each changed chat: %d messages\n", first)
	c := chats[39]
	fmt.Printf("%s: phone has up to %d, server has up to %d\n", c.name, c.phone, c.server)
	fmt.Printf("  load %d to %d now, and remember the hole %d to %d\n", c.server-page+1, c.server, c.phone+1, c.server-page)
}

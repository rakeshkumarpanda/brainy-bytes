// 4.2 Time, order and unique ids
// Program "hlc" in Go, from the Brainy Bytes System Design subject.
// Run it with go run hlc.go.

// A hybrid clock: as close to the wall clock as possible, and never out of order.
package main

import "fmt"

type Stamp struct {
	l, c int
}

// Before compares first l and then c.
func (s Stamp) Before(other Stamp) bool {
	return s.l < other.l || s.l == other.l && s.c < other.c
}

type Hybrid struct {
	clockError int
	l, c       int
}

// Now is for a local event, or when a message leaves.
func (h *Hybrid) Now(trueTime int) Stamp {
	if wall := trueTime + h.clockError; wall > h.l {
		h.l, h.c = wall, 0
	} else {
		h.c++
	}
	return Stamp{h.l, h.c}
}

// Receive is for a message with a stamp that comes in.
func (h *Hybrid) Receive(trueTime int, message Stamp) Stamp {
	wall := trueTime + h.clockError
	largest := max(wall, h.l, message.l)
	switch {
	case largest == h.l && largest == message.l:
		h.c = max(h.c, message.c) + 1
	case largest == h.l:
		h.c++
	case largest == message.l:
		h.c = message.c + 1
	default:
		h.c = 0
	}
	h.l = largest
	return Stamp{h.l, h.c}
}

func show(trueTime int, what string, wall int, s Stamp) {
	fmt.Printf("true %d  %-17s wall %4d  stamp (%d, %d)\n", trueTime, what, wall, s.l, s.c)
}

func main() {
	a, b := &Hybrid{clockError: 0}, &Hybrid{clockError: -100} // the clock of B is 100 ms behind
	s1 := a.Now(1000)
	show(1000, "A writes", 1000, s1)
	s2 := b.Receive(1020, s1)
	show(1020, "B hears of it", 1020-100, s2)
	s3 := b.Now(1050)
	show(1050, "B writes", 1050-100, s3)
	s4 := b.Now(1130)
	show(1130, "B writes again", 1130-100, s4)
	right := s1.Before(s2) && s2.Before(s3) && s3.Before(s4)
	walls := 1000 < 920 && 920 < 950 && 950 < 1030
	fmt.Println("in the right order:", right, "| by the wall clocks it would be:", walls)
}

// 8.14 The low level design round
// Program "dead" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run dead.go.

// Two employees move money between two boxes in opposite directions. Each needs both boxes at the same time.
package main

import (
	"fmt"
	"slices"
	"time"
)

type Box struct {
	name  string
	cents int
	lock  chan struct{} // room for one: the one who has put something in holds the lock
}

func NewBox(name string, cents int) *Box { return &Box{name, cents, make(chan struct{}, 1)} }

func (b *Box) Lock()   { b.lock <- struct{}{} }
func (b *Box) Unlock() { <-b.lock }

// LockWithin returns false when the lock was not free in time.
func (b *Box) LockWithin(limit time.Duration) bool {
	select {
	case b.lock <- struct{}{}:
		return true
	case <-time.After(limit):
		return false
	}
}

func move(a, b *Box, cents int, inOrder bool) string {
	first, second := a, b
	if inOrder && b.name < a.name {
		first, second = b, a
	}
	first.Lock()
	defer first.Unlock()
	time.Sleep(50 * time.Millisecond) // enough time for the other one to take his first box
	if !second.LockWithin(500 * time.Millisecond) {
		return "gave up"
	}
	defer second.Unlock()
	a.cents -= cents
	b.cents += cents
	return "done"
}

func main() {
	for _, inOrder := range []bool{false, true} {
		north, south := NewBox("north", 1000), NewBox("south", 1000)
		results := make(chan string)
		go func() { results <- move(north, south, 300, inOrder) }()
		go func() { results <- move(south, north, 100, inOrder) }()
		answers := []string{<-results, <-results}
		what := "both done"
		if slices.Contains(answers, "gave up") {
			what = "at least one gave up"
		}
		if inOrder {
			fmt.Println("always north first:", what, "north", north.cents, "south", south.cents)
		} else {
			fmt.Println("each his own order: ", what)
		}
	}
}

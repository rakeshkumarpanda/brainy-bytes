//@note The lock of Go, sync.Mutex, has no time limit. A channel with room for one value does the same job: who puts a value in has the lock, and select can stop waiting after a while. With sync.Mutex the Go runtime would notice that everybody waits and end the program with the message "all goroutines are asleep - deadlock!".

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
		//@ With the rule, both begin with the box whose name comes first.
		first, second = b, a
	}
	first.Lock()
	defer first.Unlock()
	//@ A short pause, so that the other one can take his first box.
	time.Sleep(50 * time.Millisecond) // enough time for the other one to take his first box
	//@ A lock with a time limit. Without it the program would stand here for ever.
	if !second.LockWithin(500 * time.Millisecond) {
		return "gave up"
	}
	defer second.Unlock()
	//@ Both numbers change while both locks are held.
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

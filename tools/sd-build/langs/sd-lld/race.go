package main

import (
	"fmt"
	"sync"
	"time"
)

type Lot struct {
	free    int
	guarded bool
	//@ A Mutex can be held by one goroutine at a time.
	lock    sync.Mutex
}

func (l *Lot) Enter() bool {
	if l.guarded {
		l.lock.Lock()
		//@ defer gives the lock back at the end of the function, also when something goes wrong inside.
		defer l.lock.Unlock() // one at a time until here
	}
	return l.lookThenTake()
}

func (l *Lot) lookThenTake() bool {
	if l.free <= 0 {
		return false
	}
	//@ In this pause the others are allowed to run. Without the lock they all have seen free = 1.
	time.Sleep(50 * time.Millisecond) // printing the ticket. The others are not waiting
	l.free--
	return true
}

func rush(lot *Lot, cars int) int {
	answers := make(chan bool)
	for range cars {
		go func() { answers <- lot.Enter() }()
	}
	yes := 0
	for range cars {
		if <-answers {
			yes++
		}
	}
	return yes
}

func main() {
	fmt.Println("without:", rush(&Lot{free: 1}, 8), "of 8 cars got the last spot")
	fmt.Println("with a lock:", rush(&Lot{free: 1, guarded: true}, 8), "of 8 cars got the last spot")
}

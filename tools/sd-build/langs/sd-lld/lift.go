package main

import (
	"fmt"
	"strings"
)

type State string

const (
	Idle State = "idle"
	Up   State = "up"
	Down State = "down"
)

// Lift is one lift. Each step takes one time unit: it moves one floor, or opens the door, or stands still.
type Lift struct {
	floor, top int
	//@ The state is one word. There are no fields such as isMoving or isUp that could contradict it.
	state      State
	//@ A map with the value true is the set of Go: pressing a button five times is one call.
	calls      map[int]bool
}

func NewLift(floor, top int) *Lift {
	return &Lift{floor: floor, top: top, state: Idle, calls: map[int]bool{}}
}

func (l *Lift) Call(floor int) bool {
	if floor < 0 || floor > l.top {
		return false
	}
	l.calls[floor] = true
	return true
}

//@ The table from above. The present direction wins while somebody waits there.
func (l *Lift) choose() State {
	above, below := l.top+1, -1 // the nearest call on each side, or a floor that does not exist
	for f := range l.calls {
		if f > l.floor {
			above = min(above, f)
		} else if f < l.floor {
			below = max(below, f)
		}
	}
	switch {
	case above > l.top && below < 0:
		return Idle
	case above > l.top:
		return Down
	case below < 0:
		return Up
	case l.state != Idle:
		return l.state
	case above-l.floor < l.floor-below:
		return Up
	}
	return Down
}

// Step says what the lift did: open, up, down or idle.
func (l *Lift) Step() string {
	if l.calls[l.floor] {
		//@ Opening the door is a step of its own, so the lift cannot move with an open door.
		delete(l.calls, l.floor)
		l.state = l.choose()
		return "open"
	}
	l.state = l.choose()
	switch l.state {
	case Up:
		l.floor++
	case Down:
		l.floor--
	}
	return string(l.state)
}

func main() {
	lift := NewLift(3, 9)
	for _, f := range []int{5, 2, 8, 1} {
		lift.Call(f)
	}
	answer := "no"
	if lift.Call(12) {
		answer = "yes"
	}
	fmt.Println("floor 12:", answer)
	var log []string
	moved := 0
	for t := range 40 {
		if t == 4 {
			lift.Call(6) // somebody presses while the lift is moving
		}
		did := lift.Step()
		if did == "idle" {
			break
		}
		if did == "open" {
			log = append(log, fmt.Sprintf("%d@%d", lift.floor, t))
		} else {
			moved++
		}
	}
	fmt.Println("stops:", strings.Join(log, " "))
	fmt.Println("floors moved:", moved, "and now", lift.state)
}

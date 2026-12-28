// 5.3 Sagas, durable execution, event sourcing and CQRS
// Program "saga" in Go, from the Brainy Bytes System Design subject.
// Run it with go run saga.go.

package main

import (
	"errors"
	"fmt"
	"strings"
)

var (
	errNoCar    = errors.New("no car left")
	errNoAnswer = errors.New("no answer from the hotel")
)

type step struct {
	name string
	do   func() error
	undo func() error
}

// trip stands for three companies. Each one has its own records, and there is no transaction across them.
type trip struct {
	booked       map[string]string
	noCar        bool
	hotelLineBad int
}

func (t *trip) book(what string) error {
	if what == "car" && t.noCar {
		return errNoCar
	}
	t.booked[what] = "booked"
	return nil
}

func (t *trip) cancel(what string) error {
	if what == "hotel" && t.hotelLineBad > 0 {
		t.hotelLineBad--
		return errNoAnswer
	}
	t.booked[what] = "cancelled" // doing it twice gives the same result
	return nil
}

// saga goes forward, and on a failure it undoes what was done, last one first.
func saga(steps []step) string {
	var done []step
	for _, s := range steps {
		if err := s.do(); err != nil {
			fmt.Println("  failed  ", s.name, "because", err)
			for i := len(done) - 1; i >= 0; i-- {
				old := done[i]
				tries := 1
				for errors.Is(old.undo(), errNoAnswer) { // an undo may never be given up
					tries++
				}
				fmt.Println("  undone  ", old.name, "at try", tries)
			}
			return "nothing booked"
		}
		fmt.Println("  done    ", s.name)
		done = append(done, s)
	}
	return "trip booked"
}

func main() {
	names := []string{"flight", "hotel", "car"}
	for _, t := range []*trip{{}, {noCar: true, hotelLineBad: 2}} {
		t.booked = map[string]string{}
		var steps []step
		for _, name := range names {
			steps = append(steps, step{name, func() error { return t.book(name) }, func() error { return t.cancel(name) }})
		}
		fmt.Println(saga(steps))
		var records []string
		for _, name := range names { // a map of Go has no order, so the names give it
			if state, ok := t.booked[name]; ok {
				records = append(records, name+": "+state)
			}
		}
		fmt.Printf("  records: {%s}\n", strings.Join(records, ", "))
	}
}

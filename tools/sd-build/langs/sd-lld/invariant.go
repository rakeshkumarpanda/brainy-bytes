//@note Go has no classes that inherit. The missing check is a field that switches it off, so both kinds share the rest of the code.
//@varies The random numbers of Go are others than those of Python, so the forgetful lot loses its spot in another step. The conclusion is the same.

// Random cars come and go. After every step we check the rule that must always be true.
package main

import (
	"fmt"
	"math/rand/v2"
)

type Lot struct {
	all       int // how many spots there are
	free      []string
	used      map[string]string
	forgetful bool // one check is missing
}

func NewLot(names []string, forgetful bool) *Lot {
	return &Lot{all: len(names), free: names, used: map[string]string{}, forgetful: forgetful}
}

func (l *Lot) Enter(plate string) bool {
	if _, inside := l.used[plate]; inside && !l.forgetful {
		return false
	}
	if len(l.free) == 0 {
		return false
	}
	last := len(l.free) - 1
	l.used[plate] = l.free[last]
	l.free = l.free[:last]
	return true
}

func (l *Lot) Leave(plate string) bool {
	spot, inside := l.used[plate]
	if !inside {
		return false
	}
	delete(l.used, plate)
	l.free = append(l.free, spot)
	return true
}

// broken says what is wrong, or "" when all is well.
func broken(lot *Lot) string {
	seen := map[string]bool{}
	for _, spot := range lot.free {
		seen[spot] = true
	}
	for _, spot := range lot.used {
		seen[spot] = true
	}
	if len(lot.free)+len(lot.used) != len(seen) {
		return "a spot is there twice"
	}
	if len(seen) != lot.all {
		return "a spot is lost"
	}
	return ""
}

func firstFault(lot *Lot, seed uint64, steps int) string {
	dice := rand.New(rand.NewPCG(seed, seed))
	for n := 1; n <= steps; n++ {
		what, plate := "enter", string("ABCD"[dice.IntN(4)])
		if dice.IntN(2) == 0 {
			lot.Enter(plate)
		} else {
			what = "leave"
			lot.Leave(plate)
		}
		if fault := broken(lot); fault != "" {
			return fmt.Sprintf("step %d, %s %s: %s", n, what, plate, fault)
		}
	}
	return fmt.Sprint(steps, " steps without a fault")
}

func main() {
	fmt.Println("Lot          ", firstFault(NewLot([]string{"S1", "M1", "L1"}, false), 7, 1000))
	fmt.Println("ForgetfulLot ", firstFault(NewLot([]string{"S1", "M1", "L1"}, true), 7, 1000))
}

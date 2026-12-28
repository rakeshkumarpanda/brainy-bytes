// 8.16 Mock interviews and the final exam
// Program "library" in Go, from the Brainy Bytes System Design subject.
// Run it with go run library.go.

// The core of the library task: copies, loans and a fair line of waiting readers.
package main

import (
	"fmt"
	"slices"
)

type kept struct {
	who  string
	last int // the last day to fetch the copy
}

type title struct {
	free  int            // copies on the shelf
	loans map[string]int // reader -> last day
	line  []string       // readers who wait
	kept  []kept         // copies that were laid aside
}

type library struct {
	titles     map[string]*title
	days, hold int
}

func newLibrary(copies map[string]int, days, hold int) *library {
	l := &library{map[string]*title{}, days, hold}
	for name, free := range copies {
		l.titles[name] = &title{free: free, loans: map[string]int{}}
	}
	return l
}

func (l *library) borrow(who, name string, today int) string {
	t, found := l.titles[name]
	if !found {
		return "no"
	}
	l.expire(t, today)
	if _, has := t.loans[who]; has {
		return "no"
	}
	aside := slices.IndexFunc(t.kept, func(k kept) bool { return k.who == who })
	switch {
	case aside >= 0: // a copy was laid aside for this reader
		t.kept = slices.Delete(t.kept, aside, aside+1)
	case t.free > 0:
		t.free--
	default:
		if !slices.Contains(t.line, who) {
			t.line = append(t.line, who)
		}
		return fmt.Sprintf("place %d in line", slices.Index(t.line, who)+1)
	}
	t.loans[who] = today + l.days
	return fmt.Sprintf("until day %d", today+l.days)
}

func (l *library) giveBack(who, name string, today int) string {
	t, found := l.titles[name]
	if !found {
		return "no"
	}
	if _, has := t.loans[who]; !has {
		return "no"
	}
	delete(t.loans, who)
	l.passOn(t, today)
	return "thanks"
}

// passOn gives a copy to the next in line, or puts it on the shelf.
func (l *library) passOn(t *title, today int) {
	if len(t.line) == 0 {
		t.free++
		return
	}
	t.kept = append(t.kept, kept{t.line[0], today + l.hold})
	t.line = t.line[1:]
}

// expire looks for copies that were laid aside and not fetched in time. The oldest stand in front.
func (l *library) expire(t *title, today int) {
	for len(t.kept) > 0 && t.kept[0].last < today {
		t.kept = t.kept[1:]
		l.passOn(t, today)
	}
}

// copies returns a number that never changes.
func (l *library) copies(name string) int {
	t := l.titles[name]
	return t.free + len(t.loans) + len(t.kept)
}

func main() {
	lib := newLibrary(map[string]int{"Momo": 1}, 14, 3)
	steps := []struct {
		act, who string
		day      int
	}{
		{"borrow", "Ada", 1}, {"borrow", "Ben", 2}, {"borrow", "Cem", 3}, {"give_back", "Ada", 9},
		{"borrow", "Dia", 10}, {"borrow", "Cem", 13}, {"give_back", "Ben", 14}, {"borrow", "Ben", 14},
	}
	for _, s := range steps {
		act := lib.borrow
		if s.act == "give_back" {
			act = lib.giveBack
		}
		fmt.Printf("day %2d %s %-9s %-16s copies %d\n", s.day, s.who, s.act, act(s.who, "Momo", s.day), lib.copies("Momo"))
	}
}

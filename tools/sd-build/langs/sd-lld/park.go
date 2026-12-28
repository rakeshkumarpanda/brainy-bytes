package main

import (
	"fmt"
	"slices"
)

type Kind string

//@ The kinds differ only in the size they need. A table is enough.
var need = map[Kind]int{"bike": 1, "car": 2, "van": 3} // the smallest spot size that fits

type Spot struct {
	Name string
	Size int
}

type Ticket struct {
	Plate string
	Spot  Spot
	Since int // minutes
}

type Fee interface{ Cents(minutes int) int }

// HourlyFee takes 300 cents for the first started hour, 200 for each further one, at most 2000 for a day of 24 hours.
type HourlyFee struct{}

func (HourlyFee) Cents(minutes int) int {
	m := max(minutes, 1)
	//@ Whole numbers for started hours: 61 minutes become 2.
	days, hours := m/1440, (m%1440+59)/60
	today := 0
	if hours > 0 {
		today = min(2000, 300+200*(hours-1))
	}
	return days*2000 + today
}

type ParkingLot struct {
	free    []Spot            // small ones first
	tickets map[string]Ticket // plate to ticket
	fee     Fee
}

func bySize(a, b Spot) int { return a.Size - b.Size }

func NewParkingLot(spots []Spot, fee Fee) *ParkingLot {
	//@ Sorted by size, so the first one that fits is the smallest one that fits.
	free := slices.SortedStableFunc(slices.Values(spots), bySize)
	return &ParkingLot{free: free, tickets: map[string]Ticket{}, fee: fee}
}

//@ The second result says whether there is a ticket at all. That is the usual way in Go to say no.
func (l *ParkingLot) Enter(plate string, kind Kind, now int) (Ticket, bool) {
	if _, inside := l.tickets[plate]; inside {
		return Ticket{}, false
	}
	i := slices.IndexFunc(l.free, func(s Spot) bool { return s.Size >= need[kind] })
	if i < 0 {
		return Ticket{}, false
	}
	ticket := Ticket{plate, l.free[i], now}
	//@ The spot leaves the board and goes onto a slip in the same method.
	l.free = slices.Delete(l.free, i, i+1)
	l.tickets[plate] = ticket
	return ticket, true
}

func (l *ParkingLot) Leave(plate string, now int) (cents int, ok bool) {
	ticket, inside := l.tickets[plate]
	if !inside {
		return 0, false
	}
	delete(l.tickets, plate)
	l.free = append(l.free, ticket.Spot)
	slices.SortStableFunc(l.free, bySize)
	return l.fee.Cents(now - ticket.Since), true
}

func main() {
	lot := NewParkingLot([]Spot{{"L1", 3}, {"M1", 2}, {"S1", 1}, {"M2", 2}}, HourlyFee{})
	enter := func(plate string, kind Kind, now int) {
		if t, ok := lot.Enter(plate, kind, now); ok {
			fmt.Printf("%s %s: spot %s\n", plate, kind, t.Spot.Name)
		} else {
			fmt.Printf("%s %s: no\n", plate, kind)
		}
	}
	enter("B7", "bike", 0)
	enter("C1", "car", 5)
	enter("C2", "car", 10)
	enter("C3", "car", 20)
	enter("V9", "van", 30)
	enter("C1", "car", 31)
	cents, _ := lot.Leave("C3", 115)
	fmt.Println("C3 pays", cents)
	answer := "yes"
	if _, ok := lot.Leave("C3", 116); !ok {
		answer = "no"
	}
	fmt.Println("C3 again:", answer)
	enter("V9", "van", 120)
	cents, _ = lot.Leave("V9", 120+1440+61)
	fmt.Println("V9 pays", cents)
}

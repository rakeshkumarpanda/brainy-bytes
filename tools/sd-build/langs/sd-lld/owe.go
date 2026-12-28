package main

import (
	"fmt"
	"maps"
	"slices"
)

type Payment struct {
	From, To string
	Cents    int
}

// Shares is only a table from name to cents.
type Shares map[string]int

// equal shares the last cents out one by one, so that the shares always add up.
func equal(cents int, people []string) Shares {
	shares := Shares{}
	for i, person := range people {
		shares[person] = cents / len(people)
		if i < cents%len(people) {
			shares[person]++
		}
	}
	return shares
}

type Group struct {
	//@ A Go map has no order, so the names are kept in a list as well.
	people  []string
	balance map[string]int // above zero: gets money. The sum is always 0
}

func NewGroup(people []string) *Group {
	g := &Group{people: people, balance: map[string]int{}}
	for _, p := range people {
		g.balance[p] = 0
	}
	return g
}

func (g *Group) Spend(payer string, cents int, shares Shares) bool {
	//@ All checks stand before the first change. A wrong expense leaves everything as it was.
	_, known := g.balance[payer]
	sum := 0
	for person, share := range shares {
		if _, ok := g.balance[person]; !ok {
			return false
		}
		sum += share
	}
	if !known || cents <= 0 || sum != cents {
		return false
	}
	//@ The payer gets the full amount, and all who share it pay their part, the payer too if he took part.
	g.balance[payer] += cents
	for person, share := range shares {
		g.balance[person] -= share
	}
	return true
}

func (g *Group) Settle() (plan []Payment) {
	left := maps.Clone(g.balance) // a copy, so that the balances stay as they are
	//@ Names decide when two people have the same balance, so the result is the same on each run.
	names := slices.Sorted(maps.Keys(left))
	for {
		poor, rich := names[0], names[0]
		for _, p := range names {
			if left[p] < left[poor] {
				poor = p
			}
			if left[p] > left[rich] {
				rich = p
			}
		}
		cents := min(-left[poor], left[rich])
		if cents == 0 {
			return plan
		}
		left[poor] += cents
		left[rich] -= cents
		plan = append(plan, Payment{poor, rich, cents})
	}
}

func main() {
	everybody := []string{"Ana", "Ben", "Cem", "Dia"}
	trip := NewGroup(everybody)
	trip.Spend("Ana", 10000, equal(10000, []string{"Ana", "Ben", "Cem"}))
	trip.Spend("Ben", 6000, equal(6000, everybody))
	trip.Spend("Cem", 2500, Shares{"Ana": 1000, "Dia": 1500})
	answer := "no"
	if trip.Spend("Dia", 900, Shares{"Ana": 400, "Ben": 400}) {
		answer = "yes"
	}
	fmt.Println("wrong sum:", answer)
	fmt.Print("balances:")
	sum := 0
	for _, p := range trip.people {
		fmt.Print(" ", p, " ", trip.balance[p])
		sum += trip.balance[p]
	}
	fmt.Println("\nsum:", sum)
	for _, p := range trip.Settle() {
		fmt.Println(p.From, "gives", p.To, p.Cents)
	}
}

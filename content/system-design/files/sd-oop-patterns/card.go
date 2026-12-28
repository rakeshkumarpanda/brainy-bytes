// 8.13 Object oriented design and patterns
// Program "card" in Go, from the Brainy Bytes System Design subject.
// Run it with go run card.go.

// The same card as an object. The number and the rules for it live in one place.
package main

import (
	"errors"
	"fmt"
)

type LunchCard struct {
	Owner string
	cents int // small letter: other packages cannot reach it
}

func NewLunchCard(owner string, cents int) (*LunchCard, error) {
	card := &LunchCard{Owner: owner}
	if cents == 0 {
		return card, nil
	}
	return card, card.TopUp(cents)
}

func (c *LunchCard) Cents() int { return c.cents }

func (c *LunchCard) TopUp(cents int) error {
	if cents <= 0 {
		return errors.New("load an amount above zero")
	}
	c.cents += cents
	return nil
}

// Pay says whether the card had enough. A wrong amount is an error.
func (c *LunchCard) Pay(cents int) (bool, error) {
	if cents <= 0 {
		return false, errors.New("pay an amount above zero")
	}
	if cents > c.cents {
		return false, nil
	}
	c.cents -= cents
	return true, nil
}

func main() {
	mira, errMira := NewLunchCard("Mira", 1200)
	tom, errTom := NewLunchCard("Tom", 500)
	if err := errors.Join(errMira, errTom); err != nil {
		fmt.Println(err)
		return
	}
	for _, lunch := range []string{"first lunch: ", "second lunch:"} {
		paid, err := mira.Pay(650)
		if err != nil {
			fmt.Println("refused:     ", err)
			continue
		}
		fmt.Println(lunch, paid, mira.Cents())
	}
	fmt.Println("Tom still has", tom.Cents())
	if err := mira.TopUp(-900); err != nil {
		fmt.Println("refused:     ", err)
	}
	fmt.Println("at the end:  ", mira.Cents())
}

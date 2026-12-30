//@note Go has no classes that inherit. Each kind holds a plain card inside and keeps the interface Payer. The WeekdayCard stops the caller with a panic, which is what an unexpected exception is in Python.

// One test for the promise of a card, run against every kind of card.
package main

import "fmt"

// Payer is the promise. Pay returns true and takes the money, or returns false and changes nothing.
type Payer interface {
	Pay(cents int) bool
	Cents() int
}

type Card struct{ cents int }

func (c *Card) Cents() int { return c.cents }

func (c *Card) Pay(cents int) bool {
	if cents > c.cents {
		return false
	}
	c.cents -= cents
	return true
}

// BonusCard keeps the promise and adds something.
type BonusCard struct {
	Card
	points int
}

func (b *BonusCard) Pay(cents int) bool {
	ok := b.Card.Pay(cents)
	if ok {
		b.points += cents / 100
	}
	return ok
}

// WeekdayCard asks for more than the promise says.
type WeekdayCard struct{ Card }

func (w *WeekdayCard) Pay(cents int) bool {
	if cents > 500 {
		panic("only small amounts")
	}
	return w.Card.Pay(cents)
}

// CreditCard gives less than the promise says.
type CreditCard struct{ Card }

func (c *CreditCard) Pay(cents int) bool {
	c.cents -= cents
	return c.cents >= 0
}

func check(card Payer) (result string) {
	//@ recover catches the panic, so that the other cards are tested as well.
	defer func() {
		if e := recover(); e != nil {
			result = fmt.Sprint("stops the caller: ", e)
		}
	}()
	if !card.Pay(650) || card.Cents() != 350 {
		return "took the wrong amount"
	}
	if card.Pay(650) {
		return "said yes without money"
	}
	if card.Cents() != 350 {
		return "said no and took the money"
	}
	return "keeps the promise"
}

func main() {
	full := Card{cents: 1000}
	fmt.Printf("%-12s%s\n", "Card", check(&full))
	full.cents = 1000
	fmt.Printf("%-12s%s\n", "BonusCard", check(&BonusCard{Card: full}))
	fmt.Printf("%-12s%s\n", "WeekdayCard", check(&WeekdayCard{full}))
	fmt.Printf("%-12s%s\n", "CreditCard", check(&CreditCard{full}))
}

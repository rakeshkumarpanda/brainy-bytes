// 8.13 Object oriented design and patterns
// Assignment: A card with a daily limit. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-cardbox.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type LimitCard struct {
	cents, limit, today int
}

func NewLimitCard(cents, limit int) *LimitCard {
	return &LimitCard{cents: cents, limit: limit}
}

func (c *LimitCard) TopUp(amount int) bool {
	if amount <= 0 {
		return false
	}
	c.cents += amount
	return true
}

func (c *LimitCard) Pay(amount int) bool {
	if amount <= 0 || amount > c.cents || c.today+amount > c.limit {
		return false
	}
	c.cents -= amount
	c.today += amount
	return true
}

func (c *LimitCard) NewDay() { c.today = 0 }

func (c *LimitCard) Balance() int { return c.cents }

// Step is one call. A call without an amount has the amount 0.
type Step struct {
	Name   string
	Amount int
}

func play(card *LimitCard, steps []Step) []any {
	var answers []any
	for _, step := range steps {
		switch step.Name {
		case "TopUp":
			answers = append(answers, card.TopUp(step.Amount))
		case "Pay":
			answers = append(answers, card.Pay(step.Amount))
		case "Balance":
			answers = append(answers, card.Balance())
		case "NewDay":
			card.NewDay()
			answers = append(answers, nil)
		}
	}
	return answers
}

func bbCheck(call, want string, test func() any) {
	defer func() {
		if problem := recover(); problem != nil {
			bfmt.Println("FAIL", call, "stopped with", problem)
		}
	}()
	var text bbytes.Buffer
	pen := bjson.NewEncoder(&text)
	pen.SetEscapeHTML(false)
	if problem := pen.Encode(test()); problem != nil {
		bfmt.Println("FAIL", call, "stopped with", problem)
		return
	}
	got := bstrings.TrimSpace(text.String())
	if got == want {
		bfmt.Println("PASS", call)
	} else {
		bfmt.Println("FAIL", call, "should give", want, "but it gave", got)
	}
}

func main() {
	bbCheck("play(NewLimitCard(2000, 800), []Step{{\"Pay\", 650}, {\"Pay\", 250}, {\"Pay\", 150}, {\"Balance\", 0}})", "[true,false,true,1200]", func() any {
		return play(NewLimitCard(2000, 800), []Step{{"Pay", 650}, {"Pay", 250}, {"Pay", 150}, {"Balance", 0}})
	})
	bbCheck("play(NewLimitCard(2000, 800), []Step{{\"Pay\", 800}, {\"Pay\", 1}, {\"NewDay\", 0}, {\"Pay\", 800}, {\"Balance\", 0}})", "[true,false,null,true,400]", func() any {
		return play(NewLimitCard(2000, 800), []Step{{"Pay", 800}, {"Pay", 1}, {"NewDay", 0}, {"Pay", 800}, {"Balance", 0}})
	})
	bbCheck("play(NewLimitCard(100, 800), []Step{{\"Pay\", 200}, {\"Pay\", -5}, {\"TopUp\", -5}, {\"TopUp\", 200}, {\"Pay\", 300}, {\"Balance\", 0}})", "[false,false,false,true,true,0]", func() any {
		return play(NewLimitCard(100, 800), []Step{{"Pay", 200}, {"Pay", -5}, {"TopUp", -5}, {"TopUp", 200}, {"Pay", 300}, {"Balance", 0}})
	})
}

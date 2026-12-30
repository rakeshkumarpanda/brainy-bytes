//@note In Go the promises belong to the one who needs them. The interfaces stand beside the Reminder, and a clock or a notebook keeps them without knowing their names.

// The reminder rule knows only two small promises: somebody tells the hour, and somebody sends a text.
package main

import (
	"fmt"
	"strings"
)

type Clock interface{ Hour() int }

type Sender interface{ Send(to, text string) }

type Guest struct {
	Name  string
	Cents int
}

type Reminder struct {
	clock  Clock
	sender Sender
}

func (r Reminder) Run(guests []Guest) string {
	if hour := r.clock.Hour(); hour < 9 || hour >= 20 {
		return "too late for messages"
	}
	for _, g := range guests {
		if g.Cents < 300 {
			r.sender.Send(g.Name, fmt.Sprintf("Your card has %.2f left", float64(g.Cents)/100))
		}
	}
	return "done"
}

// FixedClock is for tests: the hour is what we say.
type FixedClock int

func (c FixedClock) Hour() int { return int(c) }

// Notebook is for tests: it writes down instead of sending.
type Notebook struct{ sent []string }

func (n *Notebook) Send(to, text string) {
	n.sent = append(n.sent, fmt.Sprintf("(%s, %s)", to, text))
}

func main() {
	guests := []Guest{{"Mira", 550}, {"Tom", 120}}
	for _, hour := range []int{12, 23} {
		book := &Notebook{}
		result := Reminder{FixedClock(hour), book}.Run(guests)
		fmt.Printf("%d:00  %s, %d sent %s\n", hour, result, len(book.sent), strings.Join(book.sent, " "))
	}
}

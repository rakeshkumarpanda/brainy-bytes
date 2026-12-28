// 8.13 Object oriented design and patterns
// Program "loose" in Go, from the Brainy Bytes System Design subject.
// Run it with go run loose.go.

// A lunch card as open data. Three places in the program change it, and each one looks right on its own.
package main

import "fmt"

type Card struct {
	Owner string
	Cents int
}

func canteen(card *Card) { // file canteen.go
	if card.Cents > 0 {
		card.Cents -= 650
	}
}

func kiosk(card *Card) { // file kiosk.go
	if card.Cents >= 250 {
		card.Cents -= 250
	}
}

func correction(card *Card, cents int) { // file office.go
	card.Cents += cents
}

func main() {
	card := &Card{Owner: "Mira", Cents: 1200}
	canteen(card)
	fmt.Println("after lunch:       ", card.Cents)
	canteen(card)
	fmt.Println("after second lunch:", card.Cents)
	correction(card, -900) // meant as plus 900
	fmt.Println("after correction:  ", card.Cents)
}

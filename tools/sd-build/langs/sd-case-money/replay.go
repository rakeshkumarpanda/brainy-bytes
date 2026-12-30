//@note The package encoding/json writes the names of a map in sorted order, but without spaces, so the program adds them. Only the same text gives the same marks as in the lesson.
// The same orders in the same sequence give the same exchange. In another sequence they give another one.
package main

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"log"
	"strings"
)

type order struct {
	who    string
	shares int
}

type state struct {
	Money map[string]int `json:"money"`
	Stock int            `json:"stock"`
}

const empty = `{"money": {}, "stock": 10}`

func engine(orders []order, start string) string {
	var s state
	if err := json.Unmarshal([]byte(start), &s); err != nil { // begin empty, or from a saved snapshot
		log.Fatal(err)
	}
	for _, o := range orders { // one after the other: no clock, no dice, no threads
		n := min(o.shares, s.Stock)
		s.Stock -= n
		s.Money[o.who] -= n * 100
	}
	text, err := json.Marshal(s)
	if err != nil {
		log.Fatal(err)
	}
	return strings.NewReplacer(":", ": ", ",", ", ").Replace(string(text))
}

func mark(state string) string {
	hash := sha256.Sum256([]byte(state))
	return fmt.Sprintf("%x", hash[:4])
}

func main() {
	orders := []order{{"Asha", 6}, {"Bela", 6}, {"Chen", 2}} // the sequencer has given them the numbers 1, 2 and 3
	first, second := engine(orders, empty), engine(orders, empty)
	fmt.Println("first copy ", mark(first), first)
	fmt.Println("second copy", mark(second), second)
	other := engine([]order{orders[1], orders[0], orders[2]}, empty)
	fmt.Println("other order", mark(other), other)

	snapshot := engine(orders[:2], empty) // saved after order 2, then the machine died
	again := engine(orders[2:], snapshot) // a new machine loads it and replays the rest
	fmt.Println("after the crash", mark(again), "the same as before:", again == first)
}

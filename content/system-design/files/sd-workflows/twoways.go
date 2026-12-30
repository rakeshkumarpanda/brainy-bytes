// 5.3 Sagas, durable execution, event sourcing and CQRS
// Program "twoways" in Go, from the Brainy Bytes System Design subject.
// Run it with go run twoways.go.

package main

import (
	"fmt"
	"strings"
)

type bus struct {
	listeners map[string][]func()
	log       []string
}

func (b *bus) on(event string, listener func()) {
	b.listeners[event] = append(b.listeners[event], listener)
}

func (b *bus) send(event string) {
	b.log = append(b.log, event)
	for _, listener := range b.listeners[event] {
		listener()
	}
}

// dance is choreography: each team listens for one event and says another. Nobody knows the whole.
func dance(kitchen func() string) string {
	b := &bus{listeners: map[string][]func(){}}
	b.on("order placed", func() { b.send("paid") })             // payment team
	b.on("paid", func() { b.send(kitchen()) })                  // kitchen team
	b.on("cooked", func() { b.send("delivered") })              // courier team
	b.on("kitchen closed", func() { b.send("money returned") }) // payment team again
	b.send("order placed")
	return strings.Join(b.log, " > ")
}

// conductor is orchestration: one program knows the way, calls the others and looks at each answer.
func conductor(kitchen func() string) string {
	answer := kitchen()
	state := []string{"order placed", "paid", answer}
	switch answer {
	case "cooked":
		state = append(state, "delivered")
	case "kitchen closed":
		state = append(state, "money returned")
	default:
		state = append(state, fmt.Sprintf("STOP, I do not know the answer '%s'", answer))
	}
	return strings.Join(state, " > ")
}

func main() {
	for _, day := range []struct {
		name    string
		kitchen func() string
	}{
		{"a good day", func() string { return "cooked" }},
		{"no gas", func() string { return "kitchen closed" }},
		{"the kitchen renames its event", func() string { return "meal ready" }},
	} {
		fmt.Println(day.name)
		fmt.Println("  dance:    ", dance(day.kitchen))
		fmt.Println("  conductor:", conductor(day.kitchen))
	}
}

package main

import "fmt"

type Bot struct{ name string }

type Option func(*Bot)

func NewBot(opts ...Option) *Bot {
	b := &Bot{name: "bot"}
	for _, o := range opts {
		o(b)
	}
	return b
}

func main() {
	b := NewBot()
	fmt.Println(b.name, "says hi")
}

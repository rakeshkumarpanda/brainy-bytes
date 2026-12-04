package main

import "fmt"

type Bot struct{ name string }

type Option func(*Bot)

func WithName(n string) Option {
	return func(b *Bot) { b.name = n }
}

func NewBot(opts ...Option) *Bot {
	b := &Bot{name: "bot"}
	for _, o := range opts {
		o(b)
	}
	return b
}

func main() {
	b := NewBot(WithName("Gopher"))
	fmt.Println(b.name, "says hi")
}

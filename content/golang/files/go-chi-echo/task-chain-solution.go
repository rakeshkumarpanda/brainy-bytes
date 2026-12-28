package main

import "fmt"

type handler func()

func mw(name string) func(handler) handler {
	return func(next handler) handler {
		return func() {
			fmt.Print(name, " ")
			next()
			fmt.Print(" ", name)
		}
	}
}

func chain(h handler, list ...func(handler) handler) handler {
	for i := len(list) - 1; i >= 0; i-- {
		h = list[i](h)
	}
	return h
}

func main() {
	page := func() { fmt.Print("page") }
	chain(page, mw("id"), mw("log"), mw("auth"))()
	fmt.Println()
}

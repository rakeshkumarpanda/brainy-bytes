package main

import "fmt"

type Handler func() string

func items() string { return "items" }

func Tag(name string, next Handler) Handler {
	return func() string {
		return "[" + name + "]" + next()
	}
}

func main() {
	h := Tag("A", Tag("B", items))
	fmt.Println(h())
}

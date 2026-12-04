package main

import "fmt"

type Speaker interface {
	Speak() string
}

type Dog struct{}
type Cat struct{}

func (Dog) Speak() string { return "Woof" }
func (Cat) Speak() string { return "Meow" }

func main() {
	for _, s := range []Speaker{Dog{}, Cat{}} {
		fmt.Println(s.Speak())
	}
}

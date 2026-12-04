package main

import "fmt"

type Speaker interface {
	Speak() string
}

type Dog struct{}
type Cat struct{}

func main() {
	fmt.Println("add the methods")
}

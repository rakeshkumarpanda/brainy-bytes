package main

import "fmt"

var msg string

func prepare() {
	msg = "hello"
}

func main() {
	go prepare()
	fmt.Println(msg)
}

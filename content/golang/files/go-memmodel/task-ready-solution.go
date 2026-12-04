package main

import "fmt"

var msg string

func prepare(done chan<- struct{}) {
	msg = "hello"
	close(done)
}

func main() {
	done := make(chan struct{})
	go prepare(done)
	<-done
	fmt.Println(msg)
}
